# What happened to 21 spherical-code bounds in two days?

On 20 December 2026, The Overnight Lab (now Solve Overnight) submitted 21 point sets to [Henry Cohn’s table](https://spherical-codes.org/). The submission response and our same-day readback recorded all 21 as improvements. By 22 December, every one of those bounds had been improved again. The later table credited Vadim Borisov for 16 and Antoine Jay for five.

For [237 points in 12 dimensions](https://spherical-codes.org/code/12/237), the earlier cosine bound was 0.380299499895. Our coordinates gave 0.378001352743. The December 22 table gave 0.377889442831 and credited Vadim Borisov. A smaller maximum cosine gives a larger guaranteed minimum angle.

[View the comparison](https://solveovernight.org/research/spherical-codes) · [Download the data](comparison.json) · [Inspect the coordinate files](points)

## Reproduce the middle column

From the repository root with Python 3.10 or newer, run

```sh
python -I -B research/spherical-codes/replay.py
```

The script checks 323,244 pairs across the 21 configurations. Each file has one vector per line with coordinates given to 18 decimal places. The verifier converts the decimals to integers, compares positive squared normalized dot products by cross multiplication and verifies both inequalities that determine the ceiling at 12 decimal places. It prints the closest pair of rows, numbered from one.

The script verifies only our submitted coordinates. The earlier and later columns transcribe observations from the table. The current links may show newer results. An acceptance response and independently reviewed authorship are different claims. This comparison cannot establish optimality, priority or who used whose code.

## Sources and credit

Cite [Cohn’s Table of Spherical Codes, MIT DSpace](https://dspace.mit.edu/handle/1721.1/153543) for the external table. The source for each live entry is included in the JSON. The earlier records include work by Joseph Ryan Crawford, Chance Kremer, Antoine Jay and [Vadim Borisov](https://numaro.tech/research/spherical-codes/). The two searches in dimension 17 for 202 and 209 points used starts with 203 and 207 points respectively. The previous record holder for an instance need not be the source of its starting layout.

For this AI-assisted replay, cite **Solve Overnight (2026), [Spherical codes, 21 configurations submitted on 20 December 2026](https://solveovernight.org/research/spherical-codes)**. Give the commit you used. The original checker is MIT licensed. The numerical files preserve their provenance above. This release makes no new licence claim over third-party work.
