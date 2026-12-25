"""Generate fictional stock data for two outlets.

Everything is invented. The first 28 days are history, used to work out usage.
The next 60 days are demand the planner never sees, used only to test it.
"""
from __future__ import annotations

import argparse
import csv
import math
import random
from datetime import date, timedelta
from pathlib import Path

START = date(2025, 4, 1)
HISTORY_DAYS, TEST_DAYS = 28, 60
WEEKDAY = {
    "Resto Melati": [0.88, 0.88, 0.92, 0.95, 1.05, 1.22, 1.18],
    "Kios Dahlia": [1.08, 1.08, 1.06, 1.06, 0.98, 0.86, 0.80],
}
# item, group, unit, pack size, price per unit, shelf life in days, use per day (resto, kiosk)
ITEMS = [
    ("Chicken thigh", "Meat & frozen", "kg", 1, 42_000, 4, 7.5, 4.0),
    ("Beef slices", "Meat & frozen", "kg", 1, 118_000, 4, 2.6, 0),
    ("Meatballs", "Meat & frozen", "pcs", 25, 1_600, 10, 0, 75),
    ("Fresh noodles", "Meat & frozen", "portion", 10, 3_200, 5, 24, 14),
    ("Lettuce", "Vegetables", "kg", 0.5, 31_000, 4, 1.4, 0.4),
    ("Tomato", "Vegetables", "kg", 0.5, 15_000, 6, 1.8, 0.8),
    ("Chili", "Vegetables", "kg", 0.25, 64_000, 6, 0.6, 0.5),
    ("Garlic", "Vegetables", "kg", 0.5, 40_000, 14, 0.7, 0.4),
    ("Rice", "Dry goods", "kg", 10, 14_500, 180, 11, 8),
    ("Cooking oil", "Dry goods", "litre", 5, 19_000, 180, 3.2, 2.1),
    ("Flour", "Dry goods", "kg", 5, 12_000, 120, 2.0, 1.1),
    ("Soy sauce", "Dry goods", "litre", 1, 27_000, 180, 0.7, 0.5),
    ("Milk", "Drinks", "litre", 6, 18_500, 12, 4.2, 0),
    ("Coffee beans", "Drinks", "kg", 1, 210_000, 60, 0.45, 0),
    ("Tea leaves", "Drinks", "pack", 5, 9_000, 180, 1.6, 1.4),
    ("Sugar", "Drinks", "kg", 5, 17_500, 180, 1.9, 1.2),
    ("Lunch box", "Packaging", "pcs", 50, 1_100, 720, 38, 52),
    ("Plastic cup", "Packaging", "pcs", 50, 650, 720, 30, 26),
]


def demand(rng: random.Random, average: float, unit: str, outlet: str, day: date) -> float:
    value = max(0.0, rng.gauss(1, 0.18)) * average * WEEKDAY[outlet][day.weekday()]
    whole = unit in ("pcs", "portion", "pack")
    return round(value) if whole else round(value, 2)


def generate(folder: Path, seed: int = 23) -> None:
    rng = random.Random(seed)
    counts, deliveries, future = [], [], []
    last = START + timedelta(HISTORY_DAYS - 1)
    for outlet, column in (("Resto Melati", 6), ("Kios Dahlia", 7)):
        for row in ITEMS:
            name, _, unit, pack = row[:4]
            average = row[column]
            if not average:
                continue
            stock = math.ceil(average * 2.5 / pack) * pack
            counts.append((START, outlet, name, stock))
            for n in range(HISTORY_DAYS):
                day = START + timedelta(n)
                if stock < average * 2:
                    qty = math.ceil(average * rng.uniform(1.5, 3) / pack) * pack
                    deliveries.append((day, outlet, name, qty))
                    stock += qty
                stock = round(max(0, stock - demand(rng, average, unit, outlet, day)), 2)
            counts.append((last, outlet, name, stock))
            for n in range(1, TEST_DAYS + 1):
                day = last + timedelta(n)
                future.append((day, outlet, name, demand(rng, average, unit, outlet, day)))

    folder.mkdir(parents=True, exist_ok=True)
    for name, header, rows in [
        ("items", "item,group,unit,pack_size,price,shelf_life_days", [r[:6] for r in ITEMS]),
        ("stock_counts", "date,outlet,item,qty", sorted(counts)),
        ("deliveries", "date,outlet,item,qty", sorted(deliveries)),
        ("test_demand", "date,outlet,item,qty", sorted(future)),
    ]:
        with (folder / f"{name}.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(header.split(","))
            writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("data"))
    parser.add_argument("--seed", type=int, default=23)
    args = parser.parse_args()
    generate(args.out, args.seed)
    print(f"Fictional data written to {args.out}")
