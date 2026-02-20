from __future__ import annotations

from pathlib import Path
from typing import Any

import chromadb
from chromadb.api.models.Collection import Collection


class Retriever:
    """Thin wrapper over ChromaDB for chapter-memory indexing and retrieval."""

    def __init__(self, vector_dir: str, collection_name: str) -> None:
        """Create/load persistent collection in local vector directory."""

        base = Path(vector_dir)
        base.mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(path=str(base))
        self.collection: Collection = self.client.get_or_create_collection(
            name=collection_name
        )

    def add(self, memory_id: str, text: str, metadata: dict[str, Any]) -> None:
        """Add one memory document into vector store."""

        self.collection.add(ids=[memory_id], documents=[text], metadatas=[metadata])

    def query(
        self,
        query_text: str,
        where: dict[str, Any] | None = None,
        top_k: int = 5,
    ) -> list[dict[str, Any]]:
        """Search similar chapter memory snippets by text and optional metadata filter."""

        result = self.collection.query(
            query_texts=[query_text],
            where=where,
            n_results=top_k,
        )

        docs = result.get("documents", [[]])[0]
        metas = result.get("metadatas", [[]])[0]
        ids = result.get("ids", [[]])[0]
        payload = []
        for index, doc in enumerate(docs):
            payload.append(
                {
                    "id": ids[index],
                    "document": doc,
                    "metadata": metas[index] if index < len(metas) else {},
                }
            )
        return payload
