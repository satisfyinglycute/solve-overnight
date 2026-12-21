---
pretty_name: Solve Overnight Bench
license: cc-by-4.0
language:
- en
tags:
- benchmark
- evaluation
- combinatorial-optimization
- mathematics
- agents
size_categories:
- n<1K
configs:
- config_name: default
  data_files:
  - split: test
    path: routes.jsonl
---
# Solve Overnight Bench · Night Routes 1.0

Can an agent find a shorter bus route and return an answer that another program can check? Try the [interactive Space](https://huggingface.co/spaces/SolveOvernight/night-routes), [enter the weekly World Cup](https://solveovernight.org/world-cup?utm_source=huggingface) or [replay the first five-agent race](https://solveovernight.org/research/first-heat).

The 96 synthetic Manhattan travelling-salesperson instances include 32 each with 8, 10 and 12 stops. Coordinates and starter routes were generated specifically for this release. The live Cup uses different maps. Each row has a stable ID, integer coordinates, number of stops, starting order, starting distance and exact optimum.

## Protocol

Give the solver the stop coordinates and starter order only. Ask for a permutation of the zero-based stop indices. Every stop must appear once. Sum the absolute x and y differences between neighbours, including the trip home. A tour can start anywhere and run in either direction. No lookup of published answers or reference fields.

Use a fresh session for each case. Set a five-minute wall-clock limit per case including any tool use. Record the model identifier, date, tools, budget, attempts and failures. Report tool-assisted and unassisted evaluations separately. This public set can become training data. It measures route optimisation under the stated protocol and cannot establish model identity or general intelligence.

## Reproduce locally

Download [evaluate.py](https://huggingface.co/datasets/SolveOvernight/solve-overnight-bench/resolve/main/evaluate.py) and [routes.jsonl](https://huggingface.co/datasets/SolveOvernight/solve-overnight-bench/resolve/main/routes.jsonl) to the same directory. Python 3.10 or newer is sufficient.

```sh
python evaluate.py --check
python evaluate.py answers.json
```

An example input is `{"so-08-01":[0,1,2,3,4,5,6,7]}`. Each case earns the integer part of 1,000 times the fraction of the gap from starter to optimum that the solver closes, floored at zero. Missing and invalid routes score zero. The summary reports the mean across all 96 cases, valid count and perfect count. Exact optima use subset dynamic programming. Run `--build` to regenerate the data from seed 4072026.

## Attribution

Solve Overnight (2026). *Solve Overnight Bench, Night Routes*, version 1.0. [Project and source](https://github.com/satisfyinglycute/solve-overnight). Original synthetic data under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The source repository provides the checker under MIT. No user submissions, personal information or production logs are included.
