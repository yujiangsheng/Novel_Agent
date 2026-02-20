from __future__ import annotations

import json

from novel_agent.agents.common import AgentBase
from novel_agent.llm.prompts import SYSTEM_CHAPTER_EXPANDER
from novel_agent.models import ChapterOutline, WritingSpec


class ChapterExpander(AgentBase):
    """Expand under-length chapter drafts while preserving facts and continuity."""

    def expand(
        self,
        spec: WritingSpec,
        chapter: ChapterOutline,
        chapter_text: str,
        target_min_words: int,
    ) -> str:
        user_prompt = (
            "请在保持原剧情事实与因果的前提下扩写本章。\n"
            f"target_min_words: {target_min_words}\n"
            f"spec:\n{json.dumps(spec.model_dump(), ensure_ascii=False, indent=2)}\n"
            f"chapter_outline:\n{json.dumps(chapter.model_dump(), ensure_ascii=False, indent=2)}\n"
            f"chapter_text:\n{chapter_text}"
        )
        return self.ask(SYSTEM_CHAPTER_EXPANDER, user_prompt)
