"""Tests for exact binomial statistics used by the synthetic health policy."""
from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pea.stats import (
    binom_cdf,
    binom_sf,
    clopper_pearson,
    clopper_pearson_lower_one_sided,
    clopper_pearson_upper_one_sided,
    rule_of_three_upper,
)


class BinomialTests(unittest.TestCase):
    def test_cdf_and_survival_sum_to_one(self):
        for n in (1, 10, 100):
            for p in (0.001, 0.5, 0.99):
                for k in (0, 1, n // 2, n - 1, n):
                    with self.subTest(n=n, p=p, k=k):
                        upper_tail = 0.0 if k == n else binom_sf(k + 1, n, p)
                        self.assertAlmostEqual(binom_cdf(k, n, p) + upper_tail, 1.0, places=10)

    def test_edges(self):
        self.assertEqual(binom_cdf(-1, 10, 0.5), 0.0)
        self.assertEqual(binom_cdf(11, 10, 0.5), 1.0)
        self.assertEqual(binom_cdf(10, 10, 0.5), 1.0)
        self.assertEqual(binom_cdf(3, 10, 0.0), 1.0)
        self.assertEqual(binom_cdf(3, 10, 1.0), 0.0)
        self.assertEqual(binom_sf(0, 10, 0.5), 1.0)
        self.assertEqual(binom_sf(11, 10, 0.5), 0.0)
        self.assertEqual(binom_sf(1, 10, 0.0), 0.0)
        self.assertEqual(binom_sf(10, 10, 1.0), 1.0)

    def test_known_small_value(self):
        # Binomial(4, 0.5): P(X <= 2) = 11/16
        self.assertAlmostEqual(binom_cdf(2, 4, 0.5), 11 / 16, places=12)
        self.assertAlmostEqual(binom_sf(3, 4, 0.5), 5 / 16, places=12)

    def test_validation(self):
        for bad_k in (1.5, True, "3", None):
            with self.subTest(bad_k=bad_k):
                with self.assertRaises(ValueError):
                    binom_cdf(bad_k, 10, 0.5)  # type: ignore[arg-type]
                with self.assertRaises(ValueError):
                    binom_sf(bad_k, 10, 0.5)  # type: ignore[arg-type]
        for bad_n in (1.5, True, "10", None):
            with self.subTest(bad_n=bad_n):
                with self.assertRaises(ValueError):
                    binom_cdf(1, bad_n, 0.5)  # type: ignore[arg-type]
                with self.assertRaises(ValueError):
                    binom_sf(1, bad_n, 0.5)  # type: ignore[arg-type]
        for bad_p in (-0.1, 1.1, float("nan"), float("inf"), True, "0.5"):
            with self.subTest(bad_p=bad_p):
                with self.assertRaises(ValueError):
                    binom_cdf(1, 10, bad_p)  # type: ignore[arg-type]
                with self.assertRaises(ValueError):
                    binom_sf(1, 10, bad_p)  # type: ignore[arg-type]


class ClopperPearsonTests(unittest.TestCase):
    def test_reference_values(self):
        lower, upper = clopper_pearson(30, 30)
        self.assertAlmostEqual(lower, 0.884297, places=5)
        self.assertEqual(upper, 1.0)
        lower, upper = clopper_pearson(0, 300)
        self.assertEqual(lower, 0.0)
        self.assertAlmostEqual(upper, 0.012221, places=5)
        self.assertAlmostEqual(clopper_pearson_upper_one_sided(0, 300), 0.009936, places=5)
        self.assertAlmostEqual(clopper_pearson_lower_one_sided(30, 30), 0.904966, places=5)
        self.assertAlmostEqual(clopper_pearson(50, 50)[0], 0.928878, places=5)
        lower, upper = clopper_pearson(15, 1520)
        self.assertAlmostEqual(lower, 0.005534, places=5)
        self.assertAlmostEqual(upper, 0.016224, places=5)

    def test_interval_brackets_point_estimate_and_is_ordered(self):
        for n, k in ((10, 0), (10, 3), (10, 10), (200, 17)):
            lower, upper = clopper_pearson(k, n, 0.90)
            self.assertLessEqual(lower, upper)
            self.assertLessEqual(lower, k / n + 1e-12)
            self.assertGreaterEqual(upper, k / n - 1e-12)
            one_lower = clopper_pearson_lower_one_sided(k, n, 0.95)
            one_upper = clopper_pearson_upper_one_sided(k, n, 0.95)
            self.assertLessEqual(one_lower, upper)
            self.assertGreaterEqual(one_upper, lower)

    def test_higher_confidence_widens_interval(self):
        narrow = clopper_pearson(5, 100, 0.80)
        wide = clopper_pearson(5, 100, 0.99)
        self.assertLessEqual(wide[0], narrow[0])
        self.assertGreaterEqual(wide[1], narrow[1])

    def test_validation(self):
        for args in ((11, 10), (-1, 10), (1, 0), (True, 10), (1, 10, 0.0), (1, 10, 1.0), (1, 10, float("nan"))):
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    clopper_pearson(*args)  # type: ignore[arg-type]

    def test_rule_of_three_is_labelled_approximation(self):
        self.assertAlmostEqual(rule_of_three_upper(300), 0.01)
        self.assertEqual(rule_of_three_upper(1), 1.0)
        for bad in (0, -5, True):
            with self.assertRaises(ValueError):
                rule_of_three_upper(bad)  # type: ignore[arg-type]
        # The exact one-sided bound for 0/300 is strictly below the 3/n approximation.
        self.assertLess(clopper_pearson_upper_one_sided(0, 300), rule_of_three_upper(300))
        self.assertFalse(math.isnan(clopper_pearson_upper_one_sided(0, 300)))


if __name__ == "__main__":
    unittest.main()
