"""Test probability validation and arithmetic without rounding."""

import unittest

from poisson_odds.probability import Probability


class TestProbability(unittest.TestCase):
    def test_accepts_valid_values(self) -> None:
        """Accepts 0, 1, floats, and integers within [0, 1]."""
        for value, expected in ((0.0, 0.0), (1, 1.0), (0.5, 0.5)):
            with self.subTest(value=value):
                self.assertEqual(Probability(value).probability, expected)

    def test_rejects_invalid_values(self) -> None:
        """Rejects values outside [0, 1], non-finite, and non-real input."""
        for value in (
            -0.1, 1.5, float("nan"), float("inf"), float("-inf"),
            "0.5", None, 10 ** 400,
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    Probability(value)

    def test_arithmetic_without_rounding(self) -> None:
        """Match the results of float arithmetic without extra rounding."""
        first_value, second_value = 0.51234, 0.23456
        first = Probability(first_value)
        second = Probability(second_value)
        self.assertEqual(first * second, first_value * second_value)
        self.assertEqual(first + second, first_value + second_value)
        self.assertEqual(first + second_value, first_value + second_value)
        self.assertEqual(first - second_value, first_value - second_value)
        self.assertEqual(second_value + first, second_value + first_value)

    def test_percentage_format(self) -> None:
        """str and repr show the value as a percentage."""
        self.assertEqual(str(Probability(0.5)), "50.00%")
        self.assertEqual(repr(Probability(0.125)), "12.50%")

    def test_setter_validates_range(self) -> None:
        """The probability setter accepts [0, 1] and rejects other values."""
        probability = Probability(0.5)
        probability.probability = 0.7
        self.assertEqual(probability.probability, 0.7)
        for value in (-0.1, 1.1):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    probability.probability = value


if __name__ == '__main__':
    unittest.main()
