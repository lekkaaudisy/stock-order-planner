# Stock Order Planner

Decides what a small food business should buy today: which items, how much, and what to leave for tomorrow when the money runs out. A backtest then checks whether the rules hold up.

*[Versi Bahasa Indonesia](README.id.md)* · **[Read the backtest report](reports/backtest.md)**

![Three ways of ordering](reports/charts/policies.png)

> All data in this repo is fictional. Items, prices and usage are produced by [`scripts/generate_data.py`](scripts/generate_data.py) from a random seed.

## The purchase list

```
$ stock-planner plan --outlet "Kios Dahlia"

Kios Dahlia, count of 28 Apr 2025
Item               Stock  Days left   Order Unit            Cost
Chili               0.59        1.2     0.5 kg            32,000
Soy sauce           0.69        1.5       1 litre         27,000
Rice               12.98        1.7      20 kg           290,000
Lunch box             99        1.9     200 pcs          220,000  budget: 4 of 5 packs
Tea leaves             2        1.3       5 pack          45,000
Sugar               1.82        1.5       5 kg            87,500
Total Rp701,500 of Rp720,000, carried over Rp18,500
```

## How it decides

1. **Usage** = (opening count + deliveries - closing count) / days. Deliveries alone are misleading, because goods still on the shelf were not used.
2. **Minimum and maximum** = usage × days of cover, set per group in [`rules.toml`](rules.toml). If one pack is bigger than the gap, the maximum becomes minimum + one pack.
3. **Order** only when stock is at or below the minimum, in whole packs up to the maximum.
4. **Budget:** first bring every item back to its minimum, by priority and then by days left. Only after that, fill up to the maximum. Unspent money carries over.

## What the backtest shows

Levels are set on 28 days of history and tested on the next 60 days, against two common habits.

- Items ran out on 0.2% of item-days, against 18.6% when buying only once things are nearly empty.
- It held less stock than filling up twice a week, and nothing expired.
- **The budget matters more than the rule.** At 4% above the value of goods used per day there are almost no shortages. At 4% below, more than one in ten item-days has one.

![Budget against shortages](reports/charts/budget.png)

These results come from invented demand, so they show that the method works, not how much a real outlet would save.

## Run it

Needs Python 3.11 or newer.

```bash
pip install -e ".[dev]"
stock-planner plan --out output/order.csv
stock-planner plan --outlet "Kios Dahlia" --carry-over 50000
stock-planner backtest
pytest
```

## Code layout

```
rules.toml              days of cover, priorities, daily budget
src/stock_planner/
  data.py               read files, work out usage from stock counts
  planner.py            minimum, maximum, purchase list within a budget
  backtest.py           day-by-day simulation with expiry dates
  report.py             report and charts
```
