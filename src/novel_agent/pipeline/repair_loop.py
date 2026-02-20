from __future__ import annotations

import json

from novel_agent.agents.common import AgentBase
from novel_agent.llm.prompts import SYSTEM_REPAIRER
from novel_agent.models import QAResult, WritingSpec


class RepairLoop(AgentBase):
    def repair(self, spec: WritingSpec, chapter_text: str, qa_result: QAResult) -> str:
        if not qa_result.actionable_repairs:
            return chapter_text

        return self.repair_by_instructions(
            spec=spec,
            chapter_text=chapter_text,
            instructions=qa_result.actionable_repairs,
        )

    def repair_by_instructions(
        self,
        spec: WritingSpec,
        chapter_text: str,
        instructions: list[str],
    ) -> str:
        if not instructions:
            return chapter_text

        user_prompt = (
            "请只修复下列问题，保持其他段落不变。\n"
            f"spec:\n{json.dumps(spec.model_dump(), ensure_ascii=False, indent=2)}\n"
            f"issues:\n{json.dumps(instructions, ensure_ascii=False, indent=2)}\n"
            f"original_chapter:\n{chapter_text}"
        )
        return self.ask(SYSTEM_REPAIRER, user_prompt)
