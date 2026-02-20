from __future__ import annotations

from novel_agent.models import ChapterMemory
from novel_agent.memory.retriever import Retriever


class MemoryWriter:
    def __init__(self, retriever: Retriever | None = None) -> None:
        self.retriever = retriever

    def persist(self, memory: ChapterMemory) -> None:
        if self.retriever is None:
            return

        text_parts = [
            f"Chapter {memory.chapter_index} Summary: {memory.summary}",
            "New Facts:",
            *memory.new_facts,
            "Foreshadow Adds:",
            *[item.content for item in memory.foreshadow_adds],
            "Foreshadow Payoffs:",
            *memory.foreshadow_payoffs,
        ]
        composed = "\n".join(text_parts)
        self.retriever.add(
            memory_id=f"chapter-{memory.chapter_index}",
            text=composed,
            metadata={"chapter_index": memory.chapter_index, "type": "chapter_memory"},
        )
