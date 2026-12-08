[![make.fun](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/ruofanliu2027-cyber/makefun-knapsack/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/ruofanliu2027-cyber/makefun-knapsack/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

# 0/1 Knapsack Blitz — Fastest Solver

Entry for the [make.fun bounty](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313): an exact 0/1 knapsack solver in Python 3.13, standard library only.

`main.py` reads the batch of cases from `/input/<id>.in` and writes one
maximum total value per case to `/output/<id>.out`. Per case it picks the
exact method that is fast under a bound that case meets:

- every usable item fits → sum of values;
- `n × W ≤ 2,000,000` → DP over capacities (C-speed `map` inner loop);
- `n × total value ≤ 2,000,000` → DP over values (min weight);
- `n ≤ 30` → meet in the middle with a pruned Pareto frontier + bisect;
- otherwise → dominance-pruned Pareto-frontier DP as a safety net.

Zero-value items and items heavier than the capacity are dropped up front.
All methods are exact and deterministic (two runs give byte-identical output).
