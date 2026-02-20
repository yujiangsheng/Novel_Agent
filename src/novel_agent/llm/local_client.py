from __future__ import annotations

import json
from urllib.parse import urlparse

import httpx


class LocalLLMClient:
    def __init__(
        self,
        backend: str,
        base_url: str,
        model: str,
        timeout: int = 120,
        allow_remote: bool = False,
    ) -> None:
        self.backend = backend
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout
        self.allow_remote = allow_remote
        self._validate_local_endpoint()

    def _validate_local_endpoint(self) -> None:
        parsed = urlparse(self.base_url)
        host = parsed.hostname or ""
        if self.allow_remote:
            return

        local_hosts = {"127.0.0.1", "localhost", "::1"}
        if host not in local_hosts:
            raise ValueError(
                f"Refuse non-local LLM endpoint: {self.base_url}. "
                "Set allow_remote=true only if you accept data leaving local machine."
            )

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 1600,
    ) -> str:
        if self.backend.lower() == "ollama":
            return self._generate_ollama(system_prompt, user_prompt, temperature)
        if self.backend.lower() == "openai-compatible":
            return self._generate_openai_compatible(
                system_prompt, user_prompt, temperature, max_tokens
            )
        raise ValueError(f"Unsupported local backend: {self.backend}")

    def _generate_ollama(self, system_prompt: str, user_prompt: str, temperature: float) -> str:
        payload = {
            "model": self.model,
            "stream": False,
            "options": {"temperature": temperature},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        url = f"{self.base_url}/api/chat"
        with httpx.Client(timeout=self.timeout) as client:
            response = client.post(url, json=payload)
            response.raise_for_status()
            data = response.json()
        return data.get("message", {}).get("content", "").strip()

    def _generate_openai_compatible(
        self, system_prompt: str, user_prompt: str, temperature: float, max_tokens: int
    ) -> str:
        payload = {
            "model": self.model,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        url = f"{self.base_url}/v1/chat/completions"
        headers = {"Content-Type": "application/json"}

        with httpx.Client(timeout=self.timeout) as client:
            response = client.post(url, headers=headers, content=json.dumps(payload))
            response.raise_for_status()
            data = response.json()

        choices = data.get("choices", [])
        if not choices:
            return ""
        return choices[0].get("message", {}).get("content", "").strip()
