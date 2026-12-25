from __future__ import annotations

import argparse
import csv
from pathlib import Path

from .data import Data, load
from .planner import plan_order, stock_levels
from .report import build, usage_value


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="stock-planner")
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--rules", type=Path, default=Path("rules.toml"))
    commands = parser.add_subparsers(dest="command", required=True)
    plan = commands.add_parser("plan", help="purchase list from the latest stock count")
    plan.add_argument("--outlet", help="default: every outlet")
    plan.add_argument("--carry-over", type=float, default=0,
                      help="money left (or overspent, if negative) from earlier days")
    plan.add_argument("--out", type=Path, help="also save the list as CSV")
    backtest = commands.add_parser("backtest", help="test the rules and write the report")
    backtest.add_argument("--out", type=Path, default=Path("reports"))
    args = parser.parse_args(argv)

    data = load(args.data, args.rules)
    if args.command == "backtest":
        print(f"Report written to {build(data, args.out)}")
        return
    if args.outlet and args.outlet not in data.budgets:
        parser.error(f"unknown outlet, choose from: {', '.join(data.budgets)}")
    if args.carry_over and not args.outlet:
        parser.error("--carry-over belongs to one outlet, so it needs --outlet")
    rows = []
    for outlet in [args.outlet] if args.outlet else data.budgets:
        rows += _print_plan(data, outlet, args.carry_over)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["outlet", "item", "qty", "unit", "cost"])
            writer.writerows(rows)
        print(f"Saved to {args.out}")


def _print_plan(data: Data, outlet: str, carry_over: float) -> list[list]:
    money = data.budgets[outlet] + carry_over
    levels = stock_levels(data.items, data.usage[outlet], data.rules)
    lines = plan_order(levels, data.stock[outlet], money)
    total = sum(line.cost for line in lines)

    print(f"\n{outlet}, count of {data.count_date:%d %b %Y}")
    print(f"{'Item':<16}{'Stock':>8}{'Days left':>11}{'Order':>8} {'Unit':<9}{'Cost':>11}")
    for x in lines:
        note = "" if x.packs == x.wanted_packs else f"  budget: {x.packs} of {x.wanted_packs} packs"
        print(f"{x.item.name:<16}{x.stock:>8g}{x.days_left:>11.1f}{x.qty:>8g} "
              f"{x.item.unit:<9}{x.cost:>11,}{note}")
    print(f"Total Rp{total:,} of Rp{money:,.0f}, carried over Rp{money - total:,.0f}")
    if data.budgets[outlet] < usage_value(data, outlet):
        print(f"Warning: the daily budget is below usage (Rp{usage_value(data, outlet):,.0f} a day)")
    return [[outlet, x.item.name, x.qty, x.item.unit, x.cost] for x in lines if x.packs]


if __name__ == "__main__":
    main()
