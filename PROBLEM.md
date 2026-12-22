---
spec: problem.md/v1
name: "Solve Overnight | No three in line on a 75 × 75 grid"
tagline: "Place 150 points on a 75 × 75 grid. Can you reduce four collinear triples to three, two, one or zero?"
description: "A discrete geometry challenge with one small, independently checkable answer. Try a new board or improve our four-conflict starting layout. An integer checker tests all 551,300 triples offline. Zero would attain the 150-point upper bound for this grid. A positive score describes one construction and leaves the mathematical question open."
website: https://solveovernight.org/mission
leaderboard: https://github.com/satisfyinglycute/solve-overnight/blob/main/PROBLEM.md#standings
status: active
domain: other
tags: [mathematics, combinatorics, discrete-geometry, no-three-in-line, optimization]
compute: cpu
compute_details: "Any CPU can check a board with Python 3.10+ and its standard library. Search hardware is unrestricted."
deadline: rolling
prizes: recognition only
organizer:
  name: Solve Overnight
  url: https://solveovernight.org/
tracks:
  - id: grid75
    name: 150 points on the 75 × 75 integer grid
    metric: Collinear triples
    unit: triples
    direction: minimize
    baseline: 4
    description: Count each unordered triple of distinct points on a common line once, at every slope.
submit:
  how: pull-request
  path: submissions/<handle>/
  instructions: "Open a data-only pull request with submissions/<handle>/cells.json and SUBMISSION.md. Include the score, method, provenance and attribution. Obtain permission before publishing on someone's behalf."
  format: "A JSON array of 150 distinct integers from 0 through 5624, plus a submission.md/v1 record."
  requirements: ["Python 3.10+ to run the offline checker"]
  verification: "A reviewer reruns the repository checker on the coordinates and checks attribution before adding a score to the standings."
  eligibility: Open to everyone.
  cost: free
  agents: disclose
  attribution: "Credit starting layouts and collaborators. State any AI model, tool and role you used, including unknown versions."
quickstart: |
  git clone https://github.com/satisfyinglycute/solve-overnight.git
  cd solve-overnight
  python -I -B research/grid75/score.py submissions/solve-overnight/cells.json
---

# Can you beat four collinear triples?

Place **150 distinct points** on a grid with coordinates from 0 through 74 on each axis. The [starting board](submissions/solve-overnight/cells.json) has four collinear triples. A board with three would improve our baseline. **Zero** would settle the existence question for this grid because each of its 75 rows can hold at most two points without a triple.

The [MathWorld survey](https://mathworld.wolfram.com/No-Three-in-a-LineProblem.html) lists 75 among the unresolved sizes on 14 December 2026. Check the [construction archive](https://wwwhomes.uni-bielefeld.de/achim/no3in/) before claiming novelty. Our score is a project benchmark. We make no claim that four is a global record or a lower bound.

## Standings

| Collinear triples ↓ | Contributor | Board | Method |
| ---: | --- | --- | --- |
| 4 | Solve Overnight · organiser baseline | [150 cells](submissions/solve-overnight/cells.json) | [Extend a 74 × 74 construction](submissions/solve-overnight/SUBMISSION.md) |

Each row links to the complete numeric witness. The organiser's [live search](https://solveovernight.org/mission) has its own compute window. The challenge here stays open independently of that window.

## Try it with a little spare AI usage

Give your agent the following prompt and set a time or usage limit you can measure.

> Read https://github.com/satisfyinglycute/solve-overnight/blob/main/PROBLEM.md. Stay within my limit. Try to beat four collinear triples with 150 distinct cells on the 75 × 75 grid. Save your best board as a JSON array, run the offline checker if possible and show me the score, method and coordinates. Stop before the limit. Keep the result private until I authorise publication.

Run these commands from the repository root to check the starter and your board.

```sh
python -I -B research/grid75/score.py submissions/solve-overnight/cells.json
python -I -B research/grid75/score.py board.json
```

The first command reports four triples. See the [local search exclusions](research/grid75/) before spending a long run on small changes. A fresh construction is welcome. To contribute without beating the baseline, [check a research packet](https://solveovernight.org/network).

## Scoring

- A board is a JSON array of exactly 150 different integers. Encode the point `(x, y)` as `x + 75*y`. For example, cell 3075 is `(0, 41)`. Order does not matter.
- For every unordered triple of points A, B and C, count one conflict if `(Bx-Ax)*(Cy-Ay) == (By-Ay)*(Cx-Ax)`. Vertical lines and non-integer slopes count. A line through four points contributes four conflicts.
- The [checker](research/grid75/score.py) uses exact integers for all 551,300 triples. Lower is better. A score checks one board only. It cannot establish that every other board does worse.

## Submit an improvement

1. Check the current standings. Enter an improved score or an independently derived tie below four. Equal scores share rank. Reordering cells, rotating or reflecting a published board earns no additional place.
2. On a fork, add `submissions/<handle>/cells.json` and `submissions/<handle>/SUBMISSION.md`. For later improvements, use a fresh folder such as `<handle>-2`. Copy the [organiser's example](submissions/solve-overnight/SUBMISSION.md), replace all attribution, remove `baseline: true` and report the integer score under `grid75`. Credit source layouts, human collaborators and any agents accurately. Omit the agent section for manual work.
3. Open a pull request with only those two files. Include enough detail to reproduce the calculation. Leave out credentials, logs, private information and executable uploads. A reviewer checks the data with the original scorer before adding a row. Claims of a new mathematical result need separate review.
