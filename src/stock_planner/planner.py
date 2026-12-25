from __future__ import annotations

import math
from dataclasses import dataclass

from .data import GroupRule, Item


@dataclass(frozen=True)
class Level:
    item: Item
    usage: float
    minimum: float
    maximum: float
    priority: int


@dataclass(frozen=True)
class OrderLine:
    item: Item
    stock: float
    days_left: float
    wanted_packs: int  # what min-max asks for
    packs: int  # what the budget allows

    @property
    def qty(self) -> float:
        return self.packs * self.item.pack_size

    @property
    def cost(self) -> int:
        return self.packs * self.item.pack_price


def stock_levels(
    items: dict[str, Item], usage: dict[str, float], rules: dict[str, GroupRule],
    buffer: float = 1.0,
) -> list[Level]:
    """Min and max per item. `buffer` scales the minimum, to test other safety margins."""
    levels = []
    for name, per_day in usage.items():
        item, rule = items[name], rules[items[name].group]
        minimum = per_day * rule.min_days * buffer
        # Big packs: max is at least one pack above min, otherwise it could never be ordered.
        maximum = max(per_day * rule.max_days, minimum + item.pack_size)
        levels.append(Level(item, per_day, minimum, maximum, rule.priority))
    return levels


def wanted_packs(level: Level, stock: float) -> int:
    """Nothing above the minimum; at or below it, whole packs up to the maximum."""
    if stock > level.minimum:
        return 0
    # The tiny number absorbs float noise such as 2.9999999996 packs.
    return max(1, math.floor((level.maximum - stock) / level.item.pack_size + 1e-9))


def plan_order(
    levels: list[Level], stock: dict[str, float], money: float | None = None
) -> list[OrderLine]:
    """Purchase list for one outlet. `money` is today's balance; None means no limit.

    When money is short:
      1. Bring items back to their minimum, first by group priority, then by days left.
      2. Only when every item got that, use what is left to fill up towards the maximum.
    """
    queue = []
    for level in levels:
        on_hand = stock.get(level.item.name, 0)
        wanted = wanted_packs(level, on_hand)
        if wanted:
            days = on_hand / level.usage if level.usage else math.inf
            queue.append((level, on_hand, days, wanted))
    queue.sort(key=lambda q: (q[0].priority, q[2], q[0].item.name))

    packs = {q[0].item.name: 0 for q in queue}
    left = math.inf if money is None else money
    all_at_minimum = True
    for level, on_hand, _, wanted in queue:
        shortage = level.minimum - on_hand
        needed = min(wanted, max(1, math.ceil(shortage / level.item.pack_size - 1e-9)))
        bought = min(needed, _affordable(left, level.item))
        packs[level.item.name] = bought
        left -= bought * level.item.pack_price
        all_at_minimum &= bought == needed
    if all_at_minimum:
        for level, _, _, wanted in queue:
            extra = min(wanted - packs[level.item.name], _affordable(left, level.item))
            packs[level.item.name] += extra
            left -= extra * level.item.pack_price
    return [
        OrderLine(level.item, on_hand, days, wanted, packs[level.item.name])
        for level, on_hand, days, wanted in queue
    ]


def _affordable(money: float, item: Item) -> int:
    if money == math.inf:
        return 10**9
    return max(0, int(money // item.pack_price))
