"""Backtest report: numbers from the simulation, written as Markdown with charts."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, PercentFormatter

from .backtest import Result, min_max, simulate, twice_a_week, when_nearly_empty
from .data import Data
from .planner import stock_levels

INK, MUTED, GRID, AXIS, BLUE, GRAY = (
    "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#257de0", "#b9bec2"
)
OUTLET_COLORS = ["#257de0", "#f47230", "#00b894"]
BUFFERS = (0.5, 0.75, 1, 1.5, 2)
BUDGET_STEPS = [x / 100 for x in range(88, 123, 2)]
OURS = "Min-max with budget"

plt.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": ["Inter", "Arial", "DejaVu Sans"],
    "font.size": 10, "text.color": INK, "axes.labelcolor": MUTED, "axes.edgecolor": AXIS,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.axisbelow": True,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "axes.titlesize": 10.5, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "xtick.major.size": 0, "ytick.major.size": 0,
})


def rupiah(value: float) -> str:
    return f"Rp{value:,.0f}"


def usage_value(data: Data, outlet: str) -> float:
    """Average value of goods used per day: spending can't stay below this for long."""
    return sum(qty * data.items[item].price for item, qty in data.usage[outlet].items())


def run_policies(data: Data, outlet: str) -> dict[str, Result]:
    levels = stock_levels(data.items, data.usage[outlet], data.rules)
    args = data.items, data.stock[outlet], data.test_demand[outlet]
    return {
        "Buy when nearly empty": simulate(when_nearly_empty(levels), *args),
        "Fill up twice a week": simulate(twice_a_week(levels), *args),
        OURS: simulate(min_max(levels, limited=True), *args, data.budgets[outlet]),
    }


def budget_sweep(data: Data, outlet: str) -> list[tuple[float, float]]:
    levels = stock_levels(data.items, data.usage[outlet], data.rules)
    base = usage_value(data, outlet)
    return [
        (step, simulate(min_max(levels, limited=True), data.items, data.stock[outlet],
                        data.test_demand[outlet], base * step).short_rate)
        for step in BUDGET_STEPS
    ]


def enough_budget(sweep: list[tuple[float, float]], limit: float = 0.01) -> float | None:
    """Smallest tested budget from which shortages stay under the limit."""
    enough = None
    for step, short in reversed(sweep):
        if short > limit:
            break
        enough = step
    return enough


def build(data: Data, folder: Path) -> Path:
    images = folder / "charts"
    images.mkdir(parents=True, exist_ok=True)
    outlets = list(data.budgets)
    results = {o: run_policies(data, o) for o in outlets}
    sweeps = {o: budget_sweep(data, o) for o in outlets}
    _policy_chart(results, images / "policies.png")
    _budget_chart(sweeps, images / "budget.png")

    days = len(data.test_demand[outlets[0]])
    policy_rows = [
        [o, name, f"{r.short_rate:.1%}", rupiah(r.average_stock), rupiah(r.wasted),
         rupiah(r.spent / r.days)]
        for o in outlets for name, r in results[o].items()
    ]
    budget_rows = []
    for o in outlets:
        base, step = usage_value(data, o), enough_budget(sweeps[o])
        budget_rows.append([
            o, rupiah(base), rupiah(base * step) if step else "Not reached",
            f"{step:.0%}" if step else "", rupiah(data.budgets[o]),
        ])
    buffer_rows = []
    for buffer in BUFFERS:
        runs = [
            simulate(min_max(stock_levels(data.items, data.usage[o], data.rules, buffer), False),
                     data.items, data.stock[o], data.test_demand[o])
            for o in outlets
        ]
        buffer_rows.append([
            f"{buffer:g}x", *(f"{r.short_rate:.1%}" for r in runs),
            rupiah(sum(r.average_stock for r in runs)),
        ])

    text = f"""# Backtest report

Levels are set from the stock counts up to {data.count_date:%d %B %Y}, then tested on the {days} days after that. All data is fictional.

## Three ways of ordering

![Policies](charts/policies.png)

{_table(["Outlet", "Rule", "Shortages", "Average stock", "Thrown away", "Spending per day"], policy_rows, 2)}

A shortage is one item running out on one day, as a share of all items on all days. The first two rules stand in for common habits and have no budget limit.

## How low can the budget go?

![Budget](charts/budget.png)

{_table(["Outlet", "Goods used per day", "Enough budget per day", "Share of usage", "Budget in rules.toml"], budget_rows)}

"Enough" means shortages stay under 1%. Below the value of goods used per day, no ordering rule can keep up: stock runs down first, then items run out.

## How much safety stock?

Minimum levels scaled up and down, without a budget limit.

{_table(["Minimum level", *(f"Shortages, {o}" for o in outlets), "Average stock, all outlets"], buffer_rows)}

## Limits

- Usage is one average per item. Weekday patterns are covered by the safety margin, not forecast.
- Every delivery arrives the next morning and in full.
- Usage from stock counts includes waste and theft, so a leak looks like demand.
"""
    path = folder / "backtest.md"
    path.write_text(text, encoding="utf-8")
    return path


def _table(headers: list[str], rows: list[list], left: int = 1) -> str:
    align = ["---" if i < left else "---:" for i in range(len(headers))]
    return "\n".join("| " + " | ".join(map(str, r)) + " |" for r in [headers, align, *rows])


def _save(fig, path: Path, title: str, subtitle: str) -> None:
    height = fig.get_figheight()
    fig.tight_layout(rect=(0, 0, 1, 1 - 0.75 / height), w_pad=2.5)
    fig.text(0.012, 1 - 0.16 / height, title, fontsize=14, fontweight="bold", va="top")
    fig.text(0.012, 1 - 0.46 / height, subtitle, color=MUTED, va="top")
    fig.savefig(path, dpi=130, facecolor="white")
    plt.close(fig)


def _policy_chart(results: dict[str, dict[str, Result]], path: Path) -> None:
    names = list(next(iter(results.values())))
    runs = {n: [r[n] for r in results.values()] for n in names}
    panels = [
        ("Shortages", lambda rs: sum(r.short_item_days for r in rs) / sum(r.item_days for r in rs),
         lambda v: f"{v:.1%}"),
        ("Average stock value", lambda rs: sum(r.average_stock for r in rs),
         lambda v: f"Rp{v / 1e6:.1f}M"),
        ("Thrown away in the test", lambda rs: sum(r.wasted for r in rs), lambda v: f"Rp{v / 1e6:.1f}M" if v else "Nothing"),
    ]
    fig, axes = plt.subplots(1, 3, figsize=(12, 3), sharey=True)
    for ax, (title, value, label) in zip(axes, panels):
        values = [value(runs[n]) for n in names]
        ax.barh(names, values, height=0.42, color=[BLUE if n == OURS else GRAY for n in names])
        for y, v in enumerate(values):
            ax.annotate(label(v), (v, y), xytext=(6, 0), textcoords="offset points", va="center")
        ax.set_title(title)
        ax.set_xlim(0, max(values) * 1.28)
        ax.set_xticks([])
        ax.spines["bottom"].set_visible(False)
        ax.spines["left"].set_visible(True)
    axes[0].invert_yaxis()
    axes[0].tick_params(axis="y", labelcolor=INK)
    _save(fig, path, "Fewer shortages without a full storeroom",
          "All outlets together, lower is better in every panel")


def _budget_chart(sweeps: dict[str, list[tuple[float, float]]], path: Path) -> None:
    fig, ax = plt.subplots(figsize=(9, 4.3))
    for color, (outlet, points) in zip(OUTLET_COLORS, sweeps.items()):
        ax.plot(*zip(*points), color=color, lw=2, label=outlet, solid_capstyle="round")
    ax.axvline(1, color=MUTED, lw=1.5, ls=(0, (4, 2.7)))
    ax.text(1.004, 0.97, "Budget = 100% of goods used", transform=ax.get_xaxis_transform(),
            va="top", color=MUTED, fontsize=9)
    ax.set_ylim(0)
    ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0%}"))
    ax.set_xlabel("Daily budget as a share of the value of goods used per day")
    ax.grid(axis="y", color=GRID, lw=1)
    ax.legend(frameon=False, loc="center right")
    _save(fig, path, "A slightly short budget causes a lot of shortages",
          "Share of item-days with a shortage")
