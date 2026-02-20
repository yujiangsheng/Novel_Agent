from __future__ import annotations

import json

from novel_agent.agents.common import AgentBase, parse_json_output
from novel_agent.llm.prompts import SYSTEM_FINAL_AUDITOR
from novel_agent.models import NovelState


class FinalAuditor(AgentBase):
    """Run whole-book consistency audit and emit actionable chapter repair hints."""

    def audit(self, state: NovelState) -> dict:
        """Generate final audit report from aggregated novel state."""

        chapter_summaries = [
            {
                "chapter_index": memory.chapter_index,
                "summary": memory.summary,
                "new_facts": memory.new_facts,
                "foreshadow_payoffs": memory.foreshadow_payoffs,
            }
            for memory in state.chapter_memories
        ]

        user_prompt = (
            "请对整本小说进行终局一致性审计并返回 JSON。\n"
            f"writing_spec:\n{json.dumps(state.writing_spec.model_dump(), ensure_ascii=False, indent=2)}\n"
            f"chapter_summaries:\n{json.dumps(chapter_summaries, ensure_ascii=False, indent=2)}\n"
            f"relationship_graph:\n{json.dumps([edge.model_dump() for edge in state.relationship_graph], ensure_ascii=False, indent=2)}\n"
            f"timeline:\n{json.dumps([event.model_dump() for event in state.timeline], ensure_ascii=False, indent=2)}\n"
            f"foreshadow_ledger:\n{json.dumps([item.model_dump() for item in state.foreshadow_ledger], ensure_ascii=False, indent=2)}"
        )

        raw = self.ask(SYSTEM_FINAL_AUDITOR, user_prompt)
        return parse_json_output(
            raw,
            fallback={
                "consistency_score": 7.0,
                "character_arc_score": 7.0,
                "pacing_score": 7.0,
                "foreshadow_recovery_rate": 0.0,
                "unresolved_foreshadows": [],
                "critical_issues": [],
                "chapter_level_repairs": [],
            },
        )
