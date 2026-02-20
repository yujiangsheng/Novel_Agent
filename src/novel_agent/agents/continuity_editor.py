from __future__ import annotations

import json

from novel_agent.agents.common import AgentBase, parse_json_output
from novel_agent.llm.prompts import SYSTEM_CONTINUITY_EDITOR
from novel_agent.models import QAResult


class ContinuityEditor(AgentBase):
    def _normalize_score(self, value: object, default: float = 7.0) -> float:
        if not isinstance(value, (int, float)):
            return default
        score = float(value)
        if score > 10.0:
            score = score / 10.0
        return max(0.0, min(10.0, score))

    def _normalize_text_list(self, value: object) -> list[str]:
        if not isinstance(value, list):
            return []
        normalized: list[str] = []
        for item in value:
            if isinstance(item, str) and item.strip():
                normalized.append(item.strip())
                continue
            if isinstance(item, dict):
                issue = item.get("issue")
                detail = item.get("detail")
                issue_type = item.get("type")
                parts = [part for part in [issue_type, issue, detail] if isinstance(part, str) and part.strip()]
                if parts:
                    normalized.append(" | ".join(parts))
        return normalized

    def _sanitize_payload(self, parsed: dict, chapter_index: int) -> dict:
        return {
            "chapter_index": chapter_index,
            "consistency_score": self._normalize_score(parsed.get("consistency_score")),
            "character_arc_score": self._normalize_score(parsed.get("character_arc_score")),
            "plot_progress_score": self._normalize_score(parsed.get("plot_progress_score")),
            "pacing_score": self._normalize_score(parsed.get("pacing_score")),
            "foreshadow_recovery_score": self._normalize_score(parsed.get("foreshadow_recovery_score")),
            "readability_score": self._normalize_score(parsed.get("readability_score")),
            "reader_total_score": self._normalize_score(parsed.get("reader_total_score")),
            "issues": self._normalize_text_list(parsed.get("issues")),
            "actionable_repairs": self._normalize_text_list(parsed.get("actionable_repairs")),
        }

    def check(self, chapter_index: int, context_payload: dict, draft_text: str) -> QAResult:
        user_prompt = (
            "请对本章做一致性检查并返回 JSON。字段："
            "consistency_score, character_arc_score, plot_progress_score, pacing_score, foreshadow_recovery_score, readability_score, reader_total_score, issues, actionable_repairs。\n"
            f"context:\n{json.dumps(context_payload, ensure_ascii=False, indent=2)}\n"
            f"draft:\n{draft_text}"
        )
        raw = self.ask(SYSTEM_CONTINUITY_EDITOR, user_prompt)
        parsed = parse_json_output(raw, fallback={})
        if not parsed:
            parsed = {
                "consistency_score": 7.0,
                "character_arc_score": 7.0,
                "plot_progress_score": 7.0,
                "pacing_score": 7.0,
                "foreshadow_recovery_score": 7.0,
                "readability_score": 7.0,
                "reader_total_score": 7.0,
                "issues": [],
                "actionable_repairs": [],
            }
        sanitized = self._sanitize_payload(parsed, chapter_index)
        return QAResult.model_validate(sanitized)
