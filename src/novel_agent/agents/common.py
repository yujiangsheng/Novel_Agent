from __future__ import annotations

import json
import re
from typing import Any

from novel_agent.llm import LocalLLMClient


class AgentBase:
    """Shared base class that wraps LLM invocation defaults for all agents."""

    def __init__(self, llm: LocalLLMClient, temperature: float = 0.7, max_tokens: int = 1600) -> None:
        self.llm = llm
        self.temperature = temperature
        self.max_tokens = max_tokens

    def ask(self, system_prompt: str, user_prompt: str) -> str:
        """Send prompt pair to local LLM backend with configured sampling params."""

        return self.llm.generate(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
        )



def parse_json_output(text: str, fallback: Any) -> Any:
    """Parse JSON from direct output or fenced code block; return fallback on failure."""

    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    match = re.search(r"```json\s*(.*?)\s*```", text, flags=re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            return fallback

    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        snippet = text[start : end + 1]
        try:
            return json.loads(snippet)
        except json.JSONDecodeError:
            return fallback

    return fallback
