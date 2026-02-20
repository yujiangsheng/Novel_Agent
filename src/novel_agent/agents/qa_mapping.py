from __future__ import annotations

from novel_agent.models import QAResult


def qa_needs_repair(qa: QAResult, min_score: float) -> bool:
    return qa.reader_total_score < min_score or len(qa.actionable_repairs) > 0
