"""Small positive and deliberately invalid examples for the offline replay."""
import unittest
from replay import bound

ONE = "0.500000000000000000"
ZERO = "0.000000000000000000"
X = ONE + "," + ZERO
Y = ZERO + "," + ONE
DIAGONAL = ONE + "," + ONE


class Tests(unittest.TestCase):
    def test_rounding(self):
        self.assertEqual(bound([X, Y, DIAGONAL], 2, 3)[0], "0.707106781187")

    def test_exact_ceiling(self):
        self.assertEqual(bound([X, X], 2, 2), ("1.000000000000", (1, 2)))

    def test_invalid_inputs(self):
        for rows in ([X, "bad"], [X, ZERO + "," + ZERO], [X, Y], [X]):
            with self.assertRaises(ValueError):
                bound(rows, 2, 2)


if __name__ == "__main__":
    unittest.main()
