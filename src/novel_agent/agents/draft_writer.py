from __future__ import annotations

import json

from novel_agent.agents.common import AgentBase
from novel_agent.llm.prompts import SYSTEM_DRAFT_WRITER
from novel_agent.models import CharacterCard, ChapterOutline, SceneCard, WritingSpec


class DraftWriter(AgentBase):
    """Generate chapter prose from scene cards and retrieved memories."""

    def write_chapter(
        self,
        spec: WritingSpec,
        chapter: ChapterOutline,
        scenes: list[SceneCard],
        relevant_memories: list[dict],
        external_knowledge: list[dict],
        characters: dict[str, CharacterCard],
    ) -> str:
        """Compose chapter text while honoring POV/style constraints."""

        user_prompt = (
            "请根据下列场景卡写小说正文。\n"
            "必须遵守：POV 限制；每个场景都有可感知冲突；结尾有钩子。\n"
            f"spec:\n{json.dumps(spec.model_dump(), ensure_ascii=False, indent=2)}\n"
            f"chapter:\n{json.dumps(chapter.model_dump(), ensure_ascii=False, indent=2)}\n"
            f"scenes:\n{json.dumps([scene.model_dump() for scene in scenes], ensure_ascii=False, indent=2)}\n"
            f"characters:\n{json.dumps({k: v.model_dump() for k, v in characters.items()}, ensure_ascii=False, indent=2)}\n"
            f"relevant_memories:\n{json.dumps(relevant_memories, ensure_ascii=False, indent=2)}\n"
            f"external_knowledge:\n{json.dumps(external_knowledge, ensure_ascii=False, indent=2)}"
        )
        return self.ask(SYSTEM_DRAFT_WRITER, user_prompt)
