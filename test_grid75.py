"""Regression checks for the public grid challenge, without network access."""
import json
import math
import random
import unittest
from collections import Counter
from pathlib import Path

from research.grid75.score import score


ROOT = Path(__file__).resolve().parent


def direction_count(cells):
    # A triple contributes only at its first point. Equal slopes include
    # opposite rays because their directions are normalised up to sign.
    total = 0
    for i, a in enumerate(cells):
        slopes = Counter()
        for b in cells[i + 1:]:
            dx, dy = b % 75 - a % 75, b // 75 - a // 75
            g = math.gcd(dx, dy)
            if dx < 0 or (dx == 0 and dy < 0):
                g = -g
            slopes[dx // g, dy // g] += 1
        total += sum(math.comb(n, 2) for n in slopes.values())
    return total


class Grid75(unittest.TestCase):
    def test_starter(self):
        board = json.loads((ROOT / "submissions/solve-overnight/cells.json").read_text())
        core = set(map(int, (ROOT / "research/grid75/core0.txt").read_text().split()))
        self.assertEqual(sorted(core | {34, 3075}), board)
        result = score(board[::-1])
        self.assertEqual(4, result["conflicts"])
        self.assertEqual(4, direction_count(board))
        self.assertEqual(result["first_triples"],
                         [[34, 1078, 3688], [34, 5059, 5434],
                          [3075, 3142, 3147], [3075, 3539, 4699]])

    def test_many_points_on_a_line(self):
        for board in (list(range(150)), [75 * y + x for y in range(75) for x in (0, 74)]):
            result = score(board)
            self.assertEqual(result["conflicts"], 2 * math.comb(75, 3))
            self.assertEqual(len(result["first_triples"]), 10)

    def test_independent_counts(self):
        for seed in (0, 1, 75):
            board = random.Random(seed).sample(range(5625), 150)
            self.assertEqual(score(board)["conflicts"], direction_count(board))

    def test_invalid(self):
        rest = list(range(1, 150))
        for board in [None, {}, rest, [0, 150] + rest] + [
                [x] + rest for x in (True, False, 0.0, "0", None, 1, -1, 5625, [0])]:
            with self.subTest(value=str(board)[:20]), self.assertRaises(ValueError):
                score(board)


if __name__ == "__main__":
    unittest.main()
