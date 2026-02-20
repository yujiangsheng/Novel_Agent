from __future__ import annotations

import json

from novel_agent.agents.common import AgentBase, parse_json_output
from novel_agent.llm.prompts import SYSTEM_SCENE_PLANNER
from novel_agent.models import ChapterOutline, SceneCard, WritingSpec


class ScenePlanner(AgentBase):
    """Split chapter outline into executable scene cards."""

    def plan_scenes(self, chapter: ChapterOutline, spec: WritingSpec) -> list[SceneCard]:
        """Generate 3-8 scene cards or a deterministic single-scene fallback."""

        user_prompt = (
            "请将章节拆成 3~8 个场景，输出 JSON：{scenes:[...]}。"
            "每个场景字段：scene_index, location, characters, objective, conflict, information_gain, emotional_tone, twist, hook。\n"
            f"spec:\n{json.dumps(spec.model_dump(), ensure_ascii=False, indent=2)}\n"
            f"chapter:\n{json.dumps(chapter.model_dump(), ensure_ascii=False, indent=2)}"
        )
        raw = self.ask(SYSTEM_SCENE_PLANNER, user_prompt)
        parsed = parse_json_output(raw, fallback={"scenes": []})

        if parsed.get("scenes"):
            return [
                SceneCard.model_validate({**scene, "chapter_index": chapter.chapter_index})
                for scene in parsed["scenes"]
            ]

        fallback_scenes = [
            SceneCard(
                chapter_index=chapter.chapter_index,
                scene_index=1,
                location="城市街区",
                characters=[],
                objective=chapter.chapter_goal,
                conflict=chapter.conflict,
                information_gain=chapter.information_gain,
                emotional_tone=chapter.emotional_curve,
                twist="",
                hook=chapter.hook,
            )
        ]
        return fallback_scenes
