import filecmp
from datetime import date, timedelta
from pathlib import Path

import pytest
from generate_data import generate

from stock_planner.backtest import simulate
from stock_planner.cli import main
from stock_planner.data import Item, load
from stock_planner.report import OURS, build, enough_budget, run_policies

ROOT = Path(__file__).parent.parent
MILK = {"Milk": Item("Milk", "Drinks", "litre", 1, 10, 2)}


def days(*needs):
    return {date(2025, 5, 1) + timedelta(i): {"Milk": n} for i, n in enumerate(needs)}


@pytest.fixture(scope="module")
def data():
    return load(ROOT / "data", ROOT / "rules.toml")


def test_simulation_by_hand():
    # Opening 5 lasts two days. Day 1 uses 2, day 2 uses 1 and 2 expire.
    # The 3 ordered on day 1 arrive for day 2 and are used on day 3, which needs 4.
    orders = iter([3, 0, 0])
    result = simulate(lambda *_: {"Milk": next(orders)}, MILK, {"Milk": 5}, days(2, 1, 4), 20)
    assert result.wasted == 20
    assert result.short_item_days == 1 and result.item_days == 3
    assert result.spent == 30
    assert result.balances == [-10, 10, 30]
    assert result.stock_values == [30, 30, 0]


def test_enough_budget_needs_every_larger_budget_to_work_too():
    assert enough_budget([(0.9, 0.0), (1.0, 0.05), (1.1, 0.0), (1.2, 0.0)]) == 1.1
    assert enough_budget([(0.9, 0.2), (1.0, 0.1)]) is None


def test_min_max_beats_both_habits_and_stays_in_budget(data):
    for outlet in data.budgets:
        results = run_policies(data, outlet)
        ours = results.pop(OURS)
        assert all(ours.short_rate < other.short_rate for other in results.values())
        assert min(ours.balances) >= 0


def test_data_is_reproducible(tmp_path):
    generate(tmp_path)
    names = ["items.csv", "stock_counts.csv", "deliveries.csv", "test_demand.csv"]
    assert filecmp.cmpfiles(tmp_path, ROOT / "data", names, shallow=False)[0] == names


def test_report_and_plan_run(data, tmp_path, capsys, monkeypatch):
    text = build(data, tmp_path).read_text(encoding="utf-8")
    assert all((tmp_path / p).exists() for p in ("charts/policies.png", "charts/budget.png"))
    assert "None" not in text
    monkeypatch.chdir(ROOT)
    main(["plan", "--outlet", "Kios Dahlia", "--carry-over", "-700000", "--out", str(tmp_path / "o.csv")])
    assert "of Rp20,000" in capsys.readouterr().out
    assert (tmp_path / "o.csv").exists()
