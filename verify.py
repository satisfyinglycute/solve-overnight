"""Replay public Solve Overnight circle solutions without network access."""
import json
import sys
from fractions import Fraction
from itertools import combinations
from pathlib import Path


def verify(data):
    submission = data.get("submission", data)
    if submission.get("challenge") != "circles":
        raise ValueError("Expected a circles submission")
    src = submission["candidate"]
    if len(src) != 26 or any(len(row) != 3 for row in src):
        raise ValueError("Expected exactly 26 [x, y, radius] rows")
    kind = type(src[0][0])
    if kind not in (int, str) or any(type(v) is not kind for row in src for v in row):
        raise ValueError("Mixed or invalid coordinate types")
    import re
    if kind is str and any(not re.fullmatch(r"0(?:\.[0-9]{1,60})?|1(?:\.0{1,60})?", v)
                           for row in src for v in row):
        raise ValueError("Expected unit decimals with up to 60 fractional places")
    scale = 1 if kind is str else 1_000_000
    points = [(Fraction(x)/scale, Fraction(y)/scale, Fraction(r)/scale) for x,y,r in src]
    for i, (x, y, r) in enumerate(points):
        if not 0 < r <= min(x, 1-x, y, 1-y):
            raise ValueError(f"Circle {i+1} falls outside the square or has invalid radius")
    for (i,(x,y,r)), (j,(u,v,s)) in combinations(enumerate(points), 2):
        if (x-u)**2 + (y-v)**2 < (r+s)**2:
            raise ValueError(f"Circles {i+1} and {j+1} overlap")
    total = sum(r for x,y,r in points)
    if "unitScore" in data and Fraction(data["unitScore"]) != total:
        raise ValueError("Reported score differs from the exact sum")
    digits = str(int(total*10**60)).zfill(61)
    return (digits[:-60]+"."+digits[-60:]).rstrip("0").rstrip(".")


if __name__ == "__main__":
    source = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/"examples"/"circles.json"
    result = verify(json.loads(source.read_text(encoding="utf8")))
    print("26 circles, 325 pairs, all boundary checks passed")
    print("Exact sum of radii =", result)
