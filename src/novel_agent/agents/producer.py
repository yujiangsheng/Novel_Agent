from __future__ import annotations

import json

from novel_agent.agents.common import AgentBase, parse_json_output
from novel_agent.llm.prompts import SYSTEM_PRODUCER
from novel_agent.models import SynopsisInput, WritingSpec


class Producer(AgentBase):
    """Convert structured synopsis into executable writing specification."""

    def _fallback_spec(self, synopsis: SynopsisInput) -> WritingSpec:
        """Return deterministic spec when LLM output is missing or invalid."""

        return WritingSpec(
            title=synopsis.title,
            genre=synopsis.genre,
            target_words=synopsis.target_words,
            target_chapters=synopsis.target_chapters,
            pov=synopsis.narrative_style.pov,
            tone=synopsis.narrative_style.tone,
            rhythm=synopsis.narrative_style.rhythm,
            themes=synopsis.themes,
            banned_terms=[],
            audience_rating="16+",
        )

    def _sanitize_spec_payload(self, parsed: dict, synopsis: SynopsisInput) -> dict:
        """Normalize untrusted LLM JSON into strict WritingSpec-compatible payload."""

        fallback = self._fallback_spec(synopsis)

        def as_str(value: object, default: str) -> str:
            return value if isinstance(value, str) and value.strip() else default

        def as_int(value: object, default: int) -> int:
            return value if isinstance(value, int) and value > 0 else default

        def as_str_list(value: object, default: list[str]) -> list[str]:
            if isinstance(value, list):
                return [item for item in value if isinstance(item, str) and item.strip()]
            return default

        return {
            "title": as_str(parsed.get("title"), fallback.title),
            "genre": as_str(parsed.get("genre"), fallback.genre),
            "target_words": as_int(parsed.get("target_words"), fallback.target_words),
            "target_chapters": as_int(
                parsed.get("target_chapters"), fallback.target_chapters
            ),
            "pov": as_str(parsed.get("pov"), fallback.pov),
            "tone": as_str(parsed.get("tone"), fallback.tone),
            "rhythm": as_str(parsed.get("rhythm"), fallback.rhythm),
            "themes": as_str_list(parsed.get("themes"), fallback.themes),
            "banned_terms": as_str_list(parsed.get("banned_terms"), fallback.banned_terms),
            "audience_rating": as_str(
                parsed.get("audience_rating"), fallback.audience_rating
            ),
        }

    def build_spec(self, synopsis: SynopsisInput) -> WritingSpec:
        """Generate writing spec with defensive parsing and fallback strategy."""

        user_prompt = (
            "请将以下梗概转成写作规格 JSON。字段："
            "title, genre, target_words, target_chapters, pov, tone, rhythm, themes, banned_terms, audience_rating。\n"
            f"梗概输入:\n{json.dumps(synopsis.model_dump(), ensure_ascii=False, indent=2)}"
        )
        raw = self.ask(SYSTEM_PRODUCER, user_prompt)
        parsed = parse_json_output(raw, fallback={})
        if not parsed:
            return self._fallback_spec(synopsis)

        sanitized = self._sanitize_spec_payload(parsed, synopsis)
        return WritingSpec.model_validate(sanitized)
