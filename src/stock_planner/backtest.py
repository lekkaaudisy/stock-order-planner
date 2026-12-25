"""Replay ordering rules on demand they have not seen."""
from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date

from .data import Item
from .planner import Level, plan_order

# (day, stock per item, money balance) -> packs to order per item
Policy = Callable[[date, dict[str, float], float], dict[str, int]]


@dataclass
class Result:
    item_days: int = 0
    short_item_days: int = 0
    spent: int = 0
    wasted: float = 0
    stock_values: list[float] = field(default_factory=list)
    balances: list[float] = field(default_factory=list)

    @property
    def days(self) -> int:
        return len(self.stock_values)

    @property
    def short_rate(self) -> float:
        return self.short_item_days / self.item_days

    @property
    def average_stock(self) -> float:
        return sum(self.stock_values) / self.days


def simulate(
    policy: Policy, items: dict[str, Item], opening: dict[str, float],
    demand: dict[date, dict[str, float]], daily_budget: float = 0,
) -> Result:
    """Each day: serve customers, throw away expired stock, count, order for tomorrow morning."""
    # Batches are [quantity, days until expiry], oldest first.
    shelf = {name: [[qty, items[name].shelf_life]] for name, qty in opening.items()}
    result, balance = Result(), 0.0
    for day, needs in sorted(demand.items()):
        for name, need in needs.items():
            result.item_days += 1
            for batch in shelf[name]:
                used = min(batch[0], need)
                batch[0] -= used
                need -= used
            if need > 1e-6:
                result.short_item_days += 1
            for batch in shelf[name]:
                batch[1] -= 1
                if batch[1] <= 0:
                    result.wasted += batch[0] * items[name].price
                    batch[0] = 0
            shelf[name] = [b for b in shelf[name] if b[0] > 1e-6]

        stock = {name: sum(b[0] for b in batches) for name, batches in shelf.items()}
        result.stock_values.append(sum(q * items[n].price for n, q in stock.items()))

        balance += daily_budget
        cost = 0
        for name, packs in policy(day, stock, balance).items():
            if packs:
                shelf[name].append([packs * items[name].pack_size, items[name].shelf_life])
                cost += packs * items[name].pack_price
        balance -= cost
        result.spent += cost
        result.balances.append(balance)
    return result


def min_max(levels: list[Level], limited: bool) -> Policy:
    def policy(day, stock, balance):
        lines = plan_order(levels, stock, balance if limited else None)
        return {line.item.name: line.packs for line in lines}

    return policy


def when_nearly_empty(levels: list[Level]) -> Policy:
    """Common habit: buy two days' worth once less than half a day is left."""
    def policy(day, stock, balance):
        return {
            x.item.name: math.ceil(2 * x.usage / x.item.pack_size)
            for x in levels if stock[x.item.name] < 0.5 * x.usage
        }

    return policy


def twice_a_week(levels: list[Level]) -> Policy:
    """Common habit: every Sunday and Wednesday night, fill everything up to four days."""
    def policy(day, stock, balance):
        if day.weekday() not in (2, 6):
            return {}
        return {
            x.item.name: math.ceil(max(0, 4 * x.usage - stock[x.item.name]) / x.item.pack_size)
            for x in levels
        }

    return policy
