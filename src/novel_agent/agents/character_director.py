from __future__ import annotations

import json

from novel_agent.agents.common import AgentBase, parse_json_output
from novel_agent.llm.prompts import SYSTEM_CHARACTER_DIRECTOR
from novel_agent.models import CharacterCard, SynopsisInput, WritingSpec


class CharacterDirector(AgentBase):
    """Build character bible entries and fill missing arc/voice fields."""

    def build_character_bible(
        self, synopsis: SynopsisInput, spec: WritingSpec
    ) -> dict[str, CharacterCard]:
        """Generate character cards and fall back to deterministic templates."""

        user_prompt = (
            "基于输入人物，补全角色卡 JSON。返回格式："
            "{\"characters\":[{name, role, motivation, desire, fear, secret, flaw, ability, bottom_line, growth_arc, voice_signature}]}\n"
            f"spec:\n{json.dumps(spec.model_dump(), ensure_ascii=False, indent=2)}\n"
            f"characters:\n{json.dumps([c.model_dump() for c in synopsis.characters], ensure_ascii=False, indent=2)}"
        )
        raw = self.ask(SYSTEM_CHARACTER_DIRECTOR, user_prompt)
        parsed = parse_json_output(raw, fallback={"characters": []})

        cards: dict[str, CharacterCard] = {}
        if parsed.get("characters"):
            for item in parsed["characters"]:
                card = CharacterCard.model_validate(item)
                cards[card.name] = card
            return cards

        for source in synopsis.characters:
            card = CharacterCard(
                name=source.name,
                role=source.role,
                motivation=source.motivation,
                desire=source.motivation,
                fear=source.flaw or "失去重要之人",
                secret=source.secret,
                flaw=source.flaw,
                ability=source.ability,
                bottom_line=source.bottom_line,
                growth_arc="从防御走向承担",
                voice_signature="短句、克制",
            )
            cards[card.name] = card

        return cards
