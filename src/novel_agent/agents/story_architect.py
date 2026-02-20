from __future__ import annotations

import json

from novel_agent.agents.common import AgentBase, parse_json_output
from novel_agent.llm.prompts import SYSTEM_STORY_ARCHITECT
from novel_agent.models import ChapterOutline, PlotOutline, SynopsisInput, WritingSpec


class StoryArchitect(AgentBase):
    """Generate chapter-level plot outline from writing specification."""

    def _fallback_outline(self, spec: WritingSpec) -> PlotOutline:
        """Return deterministic outline if structured response parsing fails."""

        chapters = []
        avg_words = max(1200, int(spec.target_words / max(spec.target_chapters, 1)))
        for chapter_index in range(1, spec.target_chapters + 1):
            chapters.append(
                ChapterOutline(
                    chapter_index=chapter_index,
                    title=f"第{chapter_index}章",
                    target_word_count=avg_words,
                    chapter_goal="推进主线",
                    conflict="主角与阻碍对抗",
                    information_gain="揭示一条新事实",
                    emotional_curve="紧张上升",
                    hook="留下一处悬念",
                    arc_focus=[],
                    scenes=[],
                )
            )
        return PlotOutline(
            method="three-act",
            logline=f"{spec.title}：围绕{','.join(spec.themes) or '核心主题'}展开的长篇故事",
            acts=["建立", "对抗", "决断"],
            chapters=chapters,
        )

    def _sanitize_outline_payload(self, parsed: dict, spec: WritingSpec) -> dict:
        """Normalize potentially malformed outline payload into valid schema form."""

        method = parsed.get("method")
        if method not in {"three-act", "five-act", "snowflake"}:
            method = "three-act"

        acts = parsed.get("acts", [])
        normalized_acts: list[str] = []
        if isinstance(acts, list):
            for act in acts:
                if isinstance(act, str) and act.strip():
                    normalized_acts.append(act)
                elif isinstance(act, dict):
                    act_name = act.get("act_name")
                    if isinstance(act_name, str) and act_name.strip():
                        normalized_acts.append(act_name)

        chapters = parsed.get("chapters", [])
        normalized_chapters = []
        if isinstance(chapters, list):
            avg_words = max(1200, int(spec.target_words / max(spec.target_chapters, 1)))
            for index, chapter in enumerate(chapters, start=1):
                if not isinstance(chapter, dict):
                    continue
                chapter_index = chapter.get("chapter_index")
                if not isinstance(chapter_index, int) or chapter_index <= 0:
                    chapter_index = index
                normalized_chapters.append(
                    {
                        "chapter_index": chapter_index,
                        "title": chapter.get("title") if isinstance(chapter.get("title"), str) else f"第{chapter_index}章",
                        "target_word_count": chapter.get("target_word_count")
                        if isinstance(chapter.get("target_word_count"), int)
                        else avg_words,
                        "chapter_goal": chapter.get("chapter_goal") if isinstance(chapter.get("chapter_goal"), str) else "推进主线",
                        "conflict": chapter.get("conflict") if isinstance(chapter.get("conflict"), str) else "主角与阻碍对抗",
                        "information_gain": chapter.get("information_gain") if isinstance(chapter.get("information_gain"), str) else "揭示一条新事实",
                        "emotional_curve": chapter.get("emotional_curve") if isinstance(chapter.get("emotional_curve"), str) else "紧张上升",
                        "hook": chapter.get("hook") if isinstance(chapter.get("hook"), str) else "留下一处悬念",
                        "arc_focus": chapter.get("arc_focus") if isinstance(chapter.get("arc_focus"), list) else [],
                        "scenes": chapter.get("scenes") if isinstance(chapter.get("scenes"), list) else [],
                    }
                )

        return {
            "method": method,
            "logline": parsed.get("logline") if isinstance(parsed.get("logline"), str) else f"{spec.title} 的长篇故事",
            "acts": normalized_acts or ["建立", "对抗", "决断"],
            "chapters": normalized_chapters,
        }

    def build_plot_outline(self, spec: WritingSpec, synopsis: SynopsisInput) -> PlotOutline:
        """Generate robust PlotOutline with sanitization and fallback behavior."""

        user_prompt = (
            "根据写作规格与梗概生成 PlotOutline JSON。"
            "格式：method, logline, acts, chapters[]。"
            "chapter 字段：chapter_index,title,target_word_count,chapter_goal,conflict,information_gain,emotional_curve,hook,arc_focus。"
            "暂不生成 scenes。\n"
            f"spec:\n{json.dumps(spec.model_dump(), ensure_ascii=False, indent=2)}\n"
            f"synopsis:\n{json.dumps(synopsis.model_dump(), ensure_ascii=False, indent=2)}"
        )
        raw = self.ask(SYSTEM_STORY_ARCHITECT, user_prompt)
        parsed = parse_json_output(raw, fallback={})
        if not parsed:
            return self._fallback_outline(spec)

        sanitized = self._sanitize_outline_payload(parsed, spec)
        try:
            outline = PlotOutline.model_validate(sanitized)
            if outline.chapters:
                return outline
        except Exception:
            pass

        return self._fallback_outline(spec)
