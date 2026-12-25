from datetime import date

import pytest

from stock_planner.data import GroupRule, Item, average_usage
from stock_planner.planner import plan_order, stock_levels, wanted_packs

RULES = {"Fresh": GroupRule(1, 3, 1), "Dry": GroupRule(2, 5, 2)}
MEAT = Item("Meat", "Fresh", "kg", 1, 100, 4)
RICE = Item("Rice", "Dry", "kg", 10, 10, 180)  # Rp100 per pack
ITEMS = {"Meat": MEAT, "Rice": RICE}


def levels(**usage):
    return stock_levels(ITEMS, usage, RULES)


def packs(lines):
    return {line.item.name: line.packs for line in lines}


def test_usage_counts_stock_change_not_just_deliveries():
    counts = [(date(2025, 4, 1), "X", "Meat", 10.0), (date(2025, 4, 10), "X", "Meat", 30.0)]
    deliveries = [(date(2025, 4, 3), "X", "Meat", 70.0), (date(2025, 4, 11), "X", "Meat", 99.0)]
    assert average_usage(counts, deliveries)["X"]["Meat"] == 5  # (10 + 70 - 30) / 10 days


def test_levels():
    (meat,) = levels(Meat=4)
    assert (meat.minimum, meat.maximum) == (4, 12)


def test_max_leaves_room_for_one_big_pack():
    (rice,) = levels(Rice=1)  # five days is 5 kg, but a sack is 10 kg
    assert (rice.minimum, rice.maximum) == (2, 12)


@pytest.mark.parametrize("stock, expected", [(4.01, 0), (4, 8), (0, 12), (11, 0)])
def test_order_only_at_or_below_minimum(stock, expected):
    (meat,) = levels(Meat=4)
    assert wanted_packs(meat, stock) == expected


def test_no_float_noise_in_pack_count():
    chili = Item("Chili", "Fresh", "kg", 0.1, 100, 4)
    (level,) = stock_levels({"Chili": chili}, {"Chili": 0.1}, RULES)
    assert wanted_packs(level, 0) == 3


def test_short_budget_covers_minimum_of_priority_items_first():
    stock = {"Meat": 0, "Rice": 0}
    lines = plan_order(levels(Meat=4, Rice=2), stock, money=450)
    assert packs(lines) == {"Meat": 4, "Rice": 0}  # 50 left, not enough for a sack


def test_top_up_waits_until_every_item_is_at_minimum():
    stock = {"Meat": 0, "Rice": 0}
    assert packs(plan_order(levels(Meat=4, Rice=2), stock, money=500)) == {"Meat": 4, "Rice": 1}
    assert packs(plan_order(levels(Meat=4, Rice=2), stock, money=700)) == {"Meat": 6, "Rice": 1}


@pytest.mark.parametrize("money", [-500, 0, 99, 100, 1234, 5000])
def test_never_spends_more_than_available(money):
    lines = plan_order(levels(Meat=4, Rice=30), {"Meat": 1, "Rice": 3}, money)
    assert sum(line.cost for line in lines) <= max(0, money)


def test_shortest_supply_first_within_a_priority():
    fish = Item("Fish", "Fresh", "kg", 1, 100, 4)
    both = stock_levels({"Meat": MEAT, "Fish": fish}, {"Meat": 4, "Fish": 4}, RULES)
    lines = plan_order(both, {"Meat": 3, "Fish": 1}, money=100)
    assert packs(lines) == {"Fish": 1, "Meat": 0}
