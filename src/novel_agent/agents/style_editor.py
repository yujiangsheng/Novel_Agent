from __future__ import annotations

import json

from novel_agent.agents.common import AgentBase
from novel_agent.llm.prompts import SYSTEM_STYLE_EDITOR
from novel_agent.models import WritingSpec


class StyleEditor(AgentBase):
    def unify(self, spec: WritingSpec, chapter_text: str) -> str:
        user_prompt = (
            "按指定文风润色本章，但不改变事实和剧情顺序。\n"
            f"spec:\n{json.dumps(spec.model_dump(), ensure_ascii=False, indent=2)}\n"
            f"chapter:\n{chapter_text}"
        )
        return self.ask(SYSTEM_STYLE_EDITOR, user_prompt)
