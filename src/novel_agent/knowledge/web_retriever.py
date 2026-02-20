from __future__ import annotations

from urllib.parse import quote

import httpx


class WebKnowledgeRetriever:
    """Retrieve lightweight factual snippets from public web APIs (Wikipedia)."""

    def __init__(self, max_results: int = 3, timeout: int = 20) -> None:
        self.max_results = max_results
        self.timeout = timeout

    def search(self, query: str) -> list[dict]:
        if not query.strip():
            return []

        titles = self._wikipedia_opensearch(query)
        if not titles:
            return []

        snippets: list[dict] = []
        for title in titles[: self.max_results]:
            summary = self._wikipedia_summary(title)
            if not summary:
                continue
            snippets.append(
                {
                    "source": "wikipedia",
                    "title": title,
                    "url": f"https://en.wikipedia.org/wiki/{quote(title.replace(' ', '_'))}",
                    "snippet": summary,
                }
            )
        return snippets

    def _wikipedia_opensearch(self, query: str) -> list[str]:
        url = (
            "https://en.wikipedia.org/w/api.php"
            f"?action=opensearch&search={quote(query)}&limit={self.max_results}"
            "&namespace=0&format=json"
        )
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.get(url)
                response.raise_for_status()
                payload = response.json()
            titles = payload[1] if isinstance(payload, list) and len(payload) > 1 else []
            return [title for title in titles if isinstance(title, str) and title.strip()]
        except Exception:
            return []

    def _wikipedia_summary(self, title: str) -> str:
        url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{quote(title)}"
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.get(url)
                response.raise_for_status()
                payload = response.json()
            summary = payload.get("extract") if isinstance(payload, dict) else ""
            return summary if isinstance(summary, str) else ""
        except Exception:
            return ""
