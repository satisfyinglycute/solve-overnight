"""Count collinear triples in an untrusted JSON array of 150 grid cell IDs."""
import argparse
import json
from itertools import combinations
from pathlib import Path


def score(cells):
    if not isinstance(cells, list) or len(cells) != 150:
        raise ValueError("expected a JSON array of exactly 150 cells")
    if any(type(c) is not int or not 0 <= c < 75 * 75 for c in cells):
        raise ValueError("each cell must be an integer from 0 through 5624")
    if len(set(cells)) != 150:
        raise ValueError("all 150 cells must be distinct")
    points = [(c, c % 75, c // 75) for c in sorted(cells)]
    count, examples = 0, []
    for (a, x, y), (b, u, v), (c, w, z) in combinations(points, 3):
        if (u - x) * (z - y) == (v - y) * (w - x):
            count += 1
            if len(examples) < 10:
                examples.append([a, b, c])
    return {"conflicts": count, "first_triples": examples}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("board", type=Path, help="JSON array, encoded as x + 75*y")
    args = parser.parse_args()
    try:
        with args.board.open("rb") as src:
            raw = src.read(65537)
        if len(raw) > 65536:
            raise ValueError("board exceeds 64 KiB")
        result = score(json.loads(raw))
    except (ValueError, OSError, RecursionError) as exc:
        parser.error(str(exc))
    print(json.dumps(result))


if __name__ == "__main__":
    main()
