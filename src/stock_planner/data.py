from __future__ import annotations

import csv
import tomllib
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from pathlib import Path


@dataclass(frozen=True)
class Item:
    name: str
    group: str
    unit: str
    pack_size: float
    price: int  # per unit, not per pack
    shelf_life: int

    @property
    def pack_price(self) -> int:
        return round(self.pack_size * self.price)


@dataclass(frozen=True)
class GroupRule:
    min_days: float
    max_days: float
    priority: int


@dataclass
class Data:
    items: dict[str, Item]
    rules: dict[str, GroupRule]
    budgets: dict[str, int]
    usage: dict[str, dict[str, float]]  # outlet -> item -> average per day
    stock: dict[str, dict[str, float]]  # latest count
    count_date: date
    test_demand: dict[str, dict[date, dict[str, float]]]


def _rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def load(folder: Path, rules_file: Path) -> Data:
    rules = tomllib.loads(rules_file.read_text(encoding="utf-8"))
    items = {
        r["item"]: Item(r["item"], r["group"], r["unit"], float(r["pack_size"]),
                        int(r["price"]), int(r["shelf_life_days"]))
        for r in _rows(folder / "items.csv")
    }
    counts = [
        (date.fromisoformat(r["date"]), r["outlet"], r["item"], float(r["qty"]))
        for r in _rows(folder / "stock_counts.csv")
    ]
    deliveries = [
        (date.fromisoformat(r["date"]), r["outlet"], r["item"], float(r["qty"]))
        for r in _rows(folder / "deliveries.csv")
    ]
    demand: dict = defaultdict(lambda: defaultdict(dict))
    for r in _rows(folder / "test_demand.csv"):
        demand[r["outlet"]][date.fromisoformat(r["date"])][r["item"]] = float(r["qty"])

    stock: dict = defaultdict(dict)
    count_date = max(c[0] for c in counts)
    for day, outlet, item, qty in counts:
        if day == count_date:
            stock[outlet][item] = qty
    return Data(
        items, {k: GroupRule(**v) for k, v in rules["groups"].items()}, rules["daily_budget"],
        average_usage(counts, deliveries), dict(stock), count_date, dict(demand),
    )


def average_usage(counts: list[tuple], deliveries: list[tuple]) -> dict[str, dict[str, float]]:
    """Usage per day = (opening count + deliveries - closing count) / days.

    Counting stock beats adding up deliveries: a delivery still on the shelf is not usage.
    The opening count is taken in the morning and the closing count at night.
    """
    first, last = min(c[0] for c in counts), max(c[0] for c in counts)
    days = (last - first).days + 1
    used: dict = defaultdict(lambda: defaultdict(float))
    for day, outlet, item, qty in counts:
        used[outlet][item] += qty if day == first else -qty if day == last else 0
    for day, outlet, item, qty in deliveries:
        if first <= day <= last:
            used[outlet][item] += qty
    return {
        outlet: {item: max(0.0, total) / days for item, total in table.items()}
        for outlet, table in used.items()
    }
