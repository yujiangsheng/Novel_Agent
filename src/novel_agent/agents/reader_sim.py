from __future__ import annotations

import json

from novel_agent.agents.common import AgentBase, parse_json_output
from novel_agent.llm.prompts import SYSTEM_READER_SIM


class ReaderSim(AgentBase):
    """Simulate reader feedback for chapter-level readability and engagement."""

    def score(self, chapter_text: str, chapter_index: int) -> dict:
        """Return reader-facing score payload with fallback defaults."""

        user_prompt = (
            "请作为目标读者给本章打分（0-10）并给改进建议。输出 JSON。"
            "字段：reader_total_score, delight_score, suspense_score, emotion_score, clarity_score, readability_score, issues。\n"
            f"chapter_index: {chapter_index}\n"
            f"chapter_text:\n{chapter_text}"
        )
        raw = self.ask(SYSTEM_READER_SIM, user_prompt)
        return parse_json_output(
            raw,
            fallback={
                "reader_total_score": 7.0,
                "delight_score": 7.0,
                "suspense_score": 7.0,
                "emotion_score": 7.0,
                "clarity_score": 7.0,
                "readability_score": 7.0,
                "issues": [],
            },
        )
