from __future__ import annotations

from novel_agent.models import ForeshadowItem


def merge_foreshadow_items(
    current: list[ForeshadowItem],
    adds: list[ForeshadowItem],
    payoff_ids: list[str],
    chapter_index: int,
) -> list[ForeshadowItem]:
    item_map = {item.foreshadow_id: item for item in current}
    for add in adds:
        item_map[add.foreshadow_id] = add

    for payoff_id in payoff_ids:
        if payoff_id not in item_map:
            continue
        item = item_map[payoff_id]
        item.status = "paid"
        item.payoff_chapter = chapter_index

    return list(item_map.values())
