from __future__ import annotations

import argparse
import json
from pathlib import Path

from novel_agent.agents.chapter_expander import ChapterExpander
from novel_agent.config import load_config
from novel_agent.llm import LocalLLMClient
from novel_agent.models import PlotOutline, WritingSpec
from novel_agent.utils.text_metrics import estimate_text_units


SYSTEM_APPEND = "你是长篇小说扩写助手。你只追加正文，不改写既有内容。"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Expand under-length chapters in an existing novel output directory."
    )
    parser.add_argument("--root", default="output", help="Output root directory")
    parser.add_argument(
        "--config",
        default="configs/config.full-production.yaml",
        help="App config path",
    )
    parser.add_argument(
        "--mode",
        choices=["rewrite", "append"],
        default="append",
        help="rewrite: let expander rewrite full chapter; append: only append new paragraphs",
    )
    parser.add_argument(
        "--max-rounds",
        type=int,
        default=3,
        help="Max expansion rounds per chapter",
    )
    parser.add_argument(
        "--tail-chars",
        type=int,
        default=5000,
        help="When append mode, how many trailing chars from chapter to use as context",
    )
    return parser.parse_args()


def load_story_state(root: Path) -> tuple[PlotOutline, WritingSpec]:
    state_path = root / "state" / "novel_state.json"
    if not state_path.exists():
        raise FileNotFoundError(f"Missing state file: {state_path}")

    state = json.loads(state_path.read_text(encoding="utf-8"))
    plot = PlotOutline.model_validate(state["plot_outline"])
    spec = WritingSpec.model_validate(state["writing_spec"])
    return plot, spec


def append_expand(
    llm: LocalLLMClient,
    chapter_text: str,
    missing_units: int,
    tail_chars: int,
    temperature: float,
    max_tokens: int,
) -> str:
    prompt = (
        "请为下列小说章节追加一个新场景（接续原文结尾），只输出新增段落，不要重复原文。\n"
        "要求：保持人物设定和情节逻辑一致，增加冲突和信息增量，至少补充约"
        f"{max(500, missing_units)}字。\n"
        f"原文:\n{chapter_text[-tail_chars:]}"
    )

    addition = llm.generate(
        system_prompt=SYSTEM_APPEND,
        user_prompt=prompt,
        temperature=temperature,
        max_tokens=max_tokens,
    ).strip()
    if not addition:
        return chapter_text
    return chapter_text.rstrip() + "\n\n" + addition + "\n"


def main() -> None:
    args = parse_args()
    root = Path(args.root)
    cfg = load_config(Path(args.config))
    plot, spec = load_story_state(root)

    llm = LocalLLMClient(
        backend=cfg.llm.backend,
        base_url=cfg.llm.base_url,
        model=cfg.llm.model,
        timeout=cfg.llm.timeout,
        allow_remote=cfg.llm.allow_remote,
    )
    expander = ChapterExpander(
        llm=llm,
        temperature=cfg.llm.temperature,
        max_tokens=cfg.llm.max_tokens,
    )

    target_units = cfg.writing.min_chapter_words

    for chapter in plot.chapters:
        path = root / "chapters" / f"chapter_{chapter.chapter_index:02d}.md"
        if not path.exists():
            continue

        text = path.read_text(encoding="utf-8")
        rounds = 0
        while estimate_text_units(text) < target_units and rounds < max(0, args.max_rounds):
            missing = target_units - estimate_text_units(text)
            if args.mode == "rewrite":
                text = expander.expand(
                    spec=spec,
                    chapter=chapter,
                    chapter_text=text,
                    target_min_words=target_units,
                )
            else:
                text = append_expand(
                    llm=llm,
                    chapter_text=text,
                    missing_units=missing,
                    tail_chars=args.tail_chars,
                    temperature=cfg.llm.temperature,
                    max_tokens=cfg.llm.max_tokens,
                )
            rounds += 1

        path.write_text(text, encoding="utf-8")
        print(path.name, estimate_text_units(text), "rounds", rounds)


if __name__ == "__main__":
    main()
