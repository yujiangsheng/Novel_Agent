from __future__ import annotations

import json

from novel_agent.agents.common import AgentBase, parse_json_output
from novel_agent.models import ChapterMemory, ForeshadowItem, RelationshipEdge

SYSTEM_MEMORY_ANALYST = """
你是 Memory Analyst。请从章节正文中提炼结构化记忆。
输出 JSON：summary, new_facts, relationship_deltas, foreshadow_adds, foreshadow_payoffs。
relationship_deltas 每项字段：source,target,relation_type,intimacy,trust,interest,hostility,debt,attraction,rationale。
foreshadow_adds 每项字段：foreshadow_id,chapter_set,content,hint_strength,planned_payoff_chapter,payoff_method,status,payoff_chapter。
""".strip()


class MemoryAnalyst(AgentBase):
    def _normalize_rel_score(self, value: object) -> float:
        if not isinstance(value, (int, float)):
            return 0.0
        score = float(value)
        if score > 1.0 or score < -1.0:
            score = score / 10.0 if -10.0 <= score <= 10.0 else score / 100.0
        return max(-1.0, min(1.0, score))

    def _safe_string_list(self, value: object) -> list[str]:
        if not isinstance(value, list):
            return []
        items: list[str] = []
        for item in value:
            if isinstance(item, str) and item.strip():
                items.append(item.strip())
            elif isinstance(item, dict):
                parts = [v for v in item.values() if isinstance(v, str) and v.strip()]
                if parts:
                    items.append(" | ".join(parts))
        return items

    def _sanitize_delta(self, item: dict) -> dict:
        return {
            "source": item.get("source") if isinstance(item.get("source"), str) else "未知",
            "target": item.get("target") if isinstance(item.get("target"), str) else "未知",
            "relation_type": item.get("relation_type") if isinstance(item.get("relation_type"), str) else "关系变化",
            "intimacy": self._normalize_rel_score(item.get("intimacy")),
            "trust": self._normalize_rel_score(item.get("trust")),
            "interest": self._normalize_rel_score(item.get("interest")),
            "hostility": self._normalize_rel_score(item.get("hostility")),
            "debt": self._normalize_rel_score(item.get("debt")),
            "attraction": self._normalize_rel_score(item.get("attraction")),
            "rationale": item.get("rationale") if isinstance(item.get("rationale"), str) else "",
        }

    def _sanitize_foreshadow(self, item: dict, chapter_index: int, index: int) -> dict:
        hint_strength = item.get("hint_strength")
        if not isinstance(hint_strength, (int, float)):
            hint_strength = 0.5
        hint_strength = float(hint_strength)
        if hint_strength > 1.0:
            hint_strength = hint_strength / 10.0 if hint_strength <= 10.0 else hint_strength / 100.0

        planned = item.get("planned_payoff_chapter")
        planned_chapter = planned if isinstance(planned, int) and planned > 0 else None

        status = item.get("status")
        if status not in {"open", "paid", "deferred"}:
            status = "open"

        return {
            "foreshadow_id": item.get("foreshadow_id")
            if isinstance(item.get("foreshadow_id"), str)
            else f"ch{chapter_index}_fs_{index}",
            "chapter_set": chapter_index,
            "content": item.get("content") if isinstance(item.get("content"), str) else "未命名伏笔",
            "hint_strength": max(0.0, min(1.0, hint_strength)),
            "planned_payoff_chapter": planned_chapter,
            "payoff_method": item.get("payoff_method") if isinstance(item.get("payoff_method"), str) else "",
            "status": status,
            "payoff_chapter": item.get("payoff_chapter") if isinstance(item.get("payoff_chapter"), int) else None,
        }

    def extract(self, chapter_index: int, chapter_text: str, context_payload: dict) -> ChapterMemory:
        user_prompt = (
            "请提炼本章的长期记忆条目。\n"
            f"chapter_index: {chapter_index}\n"
            f"context:\n{json.dumps(context_payload, ensure_ascii=False, indent=2)}\n"
            f"chapter_text:\n{chapter_text}"
        )
        raw = self.ask(SYSTEM_MEMORY_ANALYST, user_prompt)
        parsed = parse_json_output(raw, fallback={})
        if not parsed:
            return ChapterMemory(
                chapter_index=chapter_index,
                summary=f"第{chapter_index}章推进主线。",
                new_facts=[],
                relationship_deltas=[],
                foreshadow_adds=[],
                foreshadow_payoffs=[],
            )

        raw_deltas = parsed.get("relationship_deltas") if isinstance(parsed.get("relationship_deltas"), list) else []
        deltas: list[RelationshipEdge] = []
        for item in raw_deltas:
            if not isinstance(item, dict):
                continue
            try:
                deltas.append(RelationshipEdge.model_validate(self._sanitize_delta(item)))
            except Exception:
                continue

        raw_foreshadows = parsed.get("foreshadow_adds") if isinstance(parsed.get("foreshadow_adds"), list) else []
        foreshadows: list[ForeshadowItem] = []
        for index, item in enumerate(raw_foreshadows, start=1):
            if not isinstance(item, dict):
                continue
            try:
                foreshadows.append(
                    ForeshadowItem.model_validate(
                        self._sanitize_foreshadow(item, chapter_index, index)
                    )
                )
            except Exception:
                continue

        return ChapterMemory(
            chapter_index=chapter_index,
            summary=parsed.get("summary") if isinstance(parsed.get("summary"), str) else f"第{chapter_index}章摘要缺失",
            new_facts=self._safe_string_list(parsed.get("new_facts")),
            relationship_deltas=deltas,
            foreshadow_adds=foreshadows,
            foreshadow_payoffs=self._safe_string_list(parsed.get("foreshadow_payoffs")),
        )
