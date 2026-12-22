---
spec: submission.md/v1
problem: ../../PROBLEM.md
title: "Organiser baseline from a shifted 74 × 74 configuration"
author: satisfyinglycute
date: "2026-12-22"
baseline: true
results:
  - track: grid75
    value: 4
    notes: "Reference board, reconstructed from the previously published starter."
agent:
  harness: OpenAI Codex
  role: assisted
code: ./cells.json
---

# Four conflicts in 150 points

Solve Overnight reconstructed this reference entry from the [existing witness](../../research/grid75/check_start.py). It is the organiser's starting score, recorded here on 22 December 2026. The underlying construction predates this challenge. Codex helped prepare the reconstruction, checker and documentation.

## Construction and credit

The first 148 points are the first [74 × 74 configuration](https://wwwhomes.uni-bielefeld.de/achim/no3in/download/configurations/n74_rot4.few) shifted by one on each axis. We credit the original construction, Thomas Prellberg and Achim Flammenkamp's archive. The shifted points are in [core0.txt](../../research/grid75/core0.txt). Add 34 and 3075 in the encoding `x + 75*y`. The resulting [board](cells.json) has 150 distinct cells.

## Reproduce

From the repository root, reconstruct the board and run the general checker separately.

```sh
python -I -B research/grid75/check_start.py
python -I -B research/grid75/score.py submissions/solve-overnight/cells.json
```

Both calculations give the same four unordered triples.

| Added cell | Other two cells |
| ---: | --- |
| 34 | 1078, 3688 |
| 34 | 5059, 5434 |
| 3075 | 3142, 3147 |
| 3075 | 3539, 4699 |

Each added point completes two lines. Removing both returns a conflict-free set of 148, two short of the target. The [search notes](../../research/grid75/) describe the limited neighbourhoods tested so far.
