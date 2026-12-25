# Backtest report

Levels are set from the stock counts up to 28 April 2025, then tested on the 60 days after that. All data is fictional.

## Three ways of ordering

![Policies](charts/policies.png)

| Outlet | Rule | Shortages | Average stock | Thrown away | Spending per day |
| --- | --- | ---: | ---: | ---: | ---: |
| Resto Melati | Buy when nearly empty | 19.1% | Rp1,085,087 | Rp0 | Rp1,331,950 |
| Resto Melati | Fill up twice a week | 7.1% | Rp2,776,591 | Rp1,706,690 | Rp1,359,100 |
| Resto Melati | Min-max with budget | 0.0% | Rp2,321,421 | Rp0 | Rp1,435,183 |
| Kios Dahlia | Buy when nearly empty | 18.0% | Rp571,240 | Rp0 | Rp647,625 |
| Kios Dahlia | Fill up twice a week | 2.6% | Rp1,452,447 | Rp455,580 | Rp693,775 |
| Kios Dahlia | Min-max with budget | 0.4% | Rp1,210,353 | Rp0 | Rp697,175 |

A shortage is one item running out on one day, as a share of all items on all days. The first two rules stand in for common habits and have no budget limit.

## How low can the budget go?

![Budget](charts/budget.png)

| Outlet | Goods used per day | Enough budget per day | Share of usage | Budget in rules.toml |
| --- | ---: | ---: | ---: | ---: |
| Resto Melati | Rp1,366,308 | Rp1,420,961 | 104% | Rp1,450,000 |
| Kios Dahlia | Rp672,271 | Rp699,162 | 104% | Rp720,000 |

"Enough" means shortages stay under 1%. Below the value of goods used per day, no ordering rule can keep up: stock runs down first, then items run out.

## How much safety stock?

Minimum levels scaled up and down, without a budget limit.

| Minimum level | Shortages, Resto Melati | Shortages, Kios Dahlia | Average stock, all outlets |
| --- | ---: | ---: | ---: |
| 0.5x | 5.6% | 7.2% | Rp2,951,521 |
| 0.75x | 1.1% | 1.9% | Rp3,397,924 |
| 1x | 0.0% | 0.0% | Rp3,814,573 |
| 1.5x | 0.0% | 0.0% | Rp4,771,473 |
| 2x | 0.0% | 0.0% | Rp5,821,795 |

## Limits

- Usage is one average per item. Weekday patterns are covered by the safety margin, not forecast.
- Every delivery arrives the next morning and in full.
- Usage from stock counts includes waste and theft, so a leak looks like demand.
