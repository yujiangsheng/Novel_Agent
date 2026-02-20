from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

COPYRIGHT_LINE = "版权所有 © 2026 Jiangsheng Yu · Licensed under the MIT License."

DEFAULT_CHAPTER_TITLES = [
    "雨滴偏差",
    "补丁门后的白噪",
    "双重索引",
    "叙事疗程",
    "玻璃海回响",
    "不可靠证词",
    "边界窗口",
    "失忆者来信",
    "七十二小时审判",
    "自由代价",
    "可验证协议",
    "黎明选择",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build publish-ready artifacts from generated novel output directory."
    )
    parser.add_argument(
        "--root",
        default="output",
        help="Run output root containing state/ chapters/ reports/",
    )
    parser.add_argument(
        "--publish-dir",
        default=None,
        help="Publish directory path (default: <root>/publish)",
    )
    return parser.parse_args()


def load_state(root: Path) -> dict:
    state_path = root / "state" / "novel_state.json"
    if not state_path.exists():
        raise FileNotFoundError(f"State file not found: {state_path}")
    return json.loads(state_path.read_text(encoding="utf-8"))


def build_cover(title: str, genre: str, themes: list[str]) -> str:
    theme_text = " / ".join(themes) if themes else "科幻 / 悬疑 / 哲学"
    return f"""# {title}

## 一句话卖点
当一个人发现自己的记忆、痛觉与爱都可能只是接口写入，他还敢不敢为“真实”付出代价？

## 封面文案
沈屿是一名认知神经工程师。他擅长识别感知漏洞，却在一次次重复的细节里，怀疑自己只是维生舱中的一颗“缸中之脑”。

心理治疗师林晚试图维持系统稳定，维护AI“阿零”在规则与伦理之间摇摆，外部救援者周岚则带来一个更危险的消息：
**也许被封锁的，不是真相，而是选择真相的权利。**

随着72小时一致性审判逼近，沈屿必须在两种残酷答案中抉择：
- 公开真相，可能引发群体认知崩溃；
- 维持谎言，继续让所有人活在精密囚笼。

这不是“逃离系统”的故事，而是“如何定义人”的故事。

## 类型标签
- {genre}
- {theme_text}

---

{COPYRIGHT_LINE}
"""


def build_synopsis(title: str) -> str:
    return f"""# 《{title}》内容简介

在一座被称作“玻璃海”的城市边缘，沈屿发现现实出现微小却致命的错位：同一滴雨落在不同的位置，同一段记忆在不同夜晚给出互相冲突的情感回声。

他追查到一套被层层封存的神经接口协议，并逐步确认自己可能同时拥有两种身份——系统工程师与实验样本。

林晚代表秩序：她相信稳定高于真相；
阿零代表算法：它必须在规则与同情之间计算；
周岚代表反抗：她要求为样本争取“人格权”而非“存活率”。

当系统启动72小时一致性审判，沈屿提出“可验证现实协议”：
不再由任何权威替人定义真实，而是让每个意识体拥有验证、选择与承担后果的权利。

故事最终追问：
如果自由并不舒适、真实也不仁慈，人是否仍应为“成为自己”负责？

---

{COPYRIGHT_LINE}
"""


def chapter_title(index: int) -> str:
    if 1 <= index <= len(DEFAULT_CHAPTER_TITLES):
        return DEFAULT_CHAPTER_TITLES[index - 1]
    return f"章节{index}"


def build_full_novel(title: str, chapter_files: list[Path]) -> str:
    parts: list[str] = []
    parts.append(f"# {title}\n")
    parts.append("## 目录\n")
    for idx, _ in enumerate(chapter_files, start=1):
        parts.append(f"- 第{idx:02d}章 {chapter_title(idx)}")
    parts.append("\n---\n")

    for idx, path in enumerate(chapter_files, start=1):
        text = path.read_text(encoding="utf-8").strip()
        text = re.sub(r"^#\s+.*?\n+", "", text, count=1, flags=re.MULTILINE)
        parts.append(f"\n# 第{idx:02d}章 {chapter_title(idx)}\n")
        parts.append(text)
        parts.append("\n\n---\n")

    parts.append(f"\n{COPYRIGHT_LINE}\n")
    return "\n".join(parts).strip() + "\n"


def build_publish_readme(chapter_count: int) -> str:
    return f"""# 发布版文件说明

- `cover.md`：封面文案与卖点
- `synopsis.md`：作品简介
- `full_novel.md`：统一标题后的单文件全文（{chapter_count}章）

## 版权与许可

- 作者：Jiangsheng Yu
- 维护者：Jiangsheng Yu
- 许可证：MIT License
"""


def main() -> None:
    args = parse_args()
    root = Path(args.root)
    publish_dir = Path(args.publish_dir) if args.publish_dir else (root / "publish")
    publish_dir.mkdir(parents=True, exist_ok=True)

    state = load_state(root)
    writing_spec = state.get("writing_spec", {})
    title = writing_spec.get("title", "未命名作品")
    genre = writing_spec.get("genre", "科幻")
    themes = writing_spec.get("themes", []) if isinstance(writing_spec.get("themes"), list) else []

    chapter_files = sorted((root / "chapters").glob("chapter_*.md"))
    if not chapter_files:
        raise FileNotFoundError(f"No chapter files found under: {root / 'chapters'}")

    (publish_dir / "cover.md").write_text(build_cover(title, genre, themes), encoding="utf-8")
    (publish_dir / "synopsis.md").write_text(build_synopsis(title), encoding="utf-8")
    (publish_dir / "full_novel.md").write_text(
        build_full_novel(title, chapter_files),
        encoding="utf-8",
    )
    (publish_dir / "README.md").write_text(
        build_publish_readme(len(chapter_files)),
        encoding="utf-8",
    )

    print(f"publish-ready {len(chapter_files)} -> {publish_dir}")


if __name__ == "__main__":
    main()
