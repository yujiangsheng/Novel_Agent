from __future__ import annotations

from collections.abc import Iterable

from novel_agent.models import RelationshipEdge


def normalize_score(value: float) -> float:
    return max(-1.0, min(1.0, value))


def update_relationship_graph(
    current_edges: list[RelationshipEdge], deltas: Iterable[RelationshipEdge]
) -> list[RelationshipEdge]:
    key_to_edge = {(edge.source, edge.target): edge for edge in current_edges}

    for delta in deltas:
        key = (delta.source, delta.target)
        if key not in key_to_edge:
            key_to_edge[key] = delta
            continue

        edge = key_to_edge[key]
        edge.trust = normalize_score(edge.trust + delta.trust)
        edge.intimacy = normalize_score(edge.intimacy + delta.intimacy)
        edge.interest = normalize_score(edge.interest + delta.interest)
        edge.hostility = normalize_score(edge.hostility + delta.hostility)
        edge.debt = normalize_score(edge.debt + delta.debt)
        edge.attraction = normalize_score(edge.attraction + delta.attraction)
        if delta.rationale:
            edge.rationale = delta.rationale
        if delta.relation_type:
            edge.relation_type = delta.relation_type

    return list(key_to_edge.values())
