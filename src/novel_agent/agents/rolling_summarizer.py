from __future__ import annotations

import json

from novel_agent.agents.common import AgentBase
from novel_agent.llm.prompts import SYSTEM_ROLLING_SUMMARIZER
from novel_agent.models import ChapterMemory, QAResult


class RollingSummarizer(AgentBase):
    """Maintain a compact rolling whole-book summary for long-context consistency."""

    def update(
        self,
        previous_summary: str,
        chapter_memory: ChapterMemory,
        qa: QAResult,
    ) -> str:
        user_prompt = (
            "请生成新的全书滚动摘要。\n"
            f"previous_summary:\n{previous_summary}\n"
            f"chapter_memory:\n{json.dumps(chapter_memory.model_dump(), ensure_ascii=False, indent=2)}\n"
            f"qa:\n{json.dumps(qa.model_dump(), ensure_ascii=False, indent=2)}"
        )
        summary = self.ask(SYSTEM_ROLLING_SUMMARIZER, user_prompt).strip()
        if summary:
            return summary

        fallback = (
            previous_summary + "\n" if previous_summary else ""
        ) + f"[第{chapter_memory.chapter_index}章] {chapter_memory.summary}"
        return fallback[-2000:]
