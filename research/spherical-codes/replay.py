"""Exact replay of Solve Overnight's 20 December 2026 spherical-code files.

Python 3.10+. No dependencies or network activity. The two other columns in
comparison.json are transcribed historical bounds and are not recomputed here.
"""
from itertools import combinations
import json
from math import isqrt
from pathlib import Path
import re

BASE = Path(__file__).resolve().parent
SCALE = 10**12


def coefficients(line, dim):
    parts = line.split(",")
    if len(parts) != dim or any(not re.fullmatch(r"-?0\.[0-9]{18}", x) for x in parts):
        raise ValueError("Expected signed fixed-point coordinates with 18 places")
    return tuple(int(x.replace(".", "")) for x in parts)


def bound(lines, dim, count):
    """Round the largest normalized inner product toward +infinity to 12 places."""
    if len(lines) != count or count < 2:
        raise ValueError("Point count mismatch")
    vectors = [coefficients(line, dim) for line in lines]
    norms = [sum(x*x for x in row) for row in vectors]
    if 0 in norms:
        raise ValueError("A zero vector has no direction")
    # A common factor of 10**18 cancels. All 21 maxima are positive, so
    # after finding a positive dot product only positive pairs can win.
    num, den, pair = 0, 1, None
    for i, j in combinations(range(count), 2):
        dot = sum(x*y for x, y in zip(vectors[i], vectors[j]))
        if dot > 0:
            a, b = dot*dot, norms[i]*norms[j]
            if a*den > num*b:
                num, den, pair = a, b, (i+1, j+1)
    if pair is None:
        raise ValueError("This checker expects a positive maximum")
    squared = num*SCALE*SCALE
    k = isqrt(squared // den)
    if k*k*den < squared:
        k += 1
    if not (k-1)**2*den < squared <= k*k*den:
        raise ArithmeticError("Ceiling failed")
    return f"{k // SCALE}.{k % SCALE:012d}", pair


def main():
    report = json.loads((BASE / "comparison.json").read_text(encoding="utf8"))
    cases = report["comparisons"]
    keys = {(r["dimension"], r["points"]) for r in cases}
    if len(keys) != 21 or len(cases) != 21:
        raise ValueError("Expected 21 distinct configurations")
    pairs = 0
    for r in cases:
        d, n = r["dimension"], r["points"]
        if type(d) is not int or type(n) is not int or not (2 <= d <= 24 and 2 <= n <= 250):
            raise ValueError("Unexpected problem dimensions")
        path = BASE / "points" / f"D{d}-N{n}.txt"
        actual, witness = bound(path.read_text(encoding="ascii").splitlines(), d, n)
        if actual != r["accepted"]:
            raise ValueError(f"{path.name} gives {actual}, expected {r['accepted']}")
        pairs += n*(n-1)//2
        print(f"{d:2}D  n={n:3}  {actual}  nearest rows {witness}")
    print(f"Verified {len(keys)} submitted configurations and {pairs:,} pairs.")


if __name__ == "__main__":
    main()
