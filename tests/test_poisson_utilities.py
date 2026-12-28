"""Test Poisson utility methods."""

import contextlib
import io
import unittest

from poisson_odds.poisson import Poisson


class TestPoissonUtilities(unittest.TestCase):
    def setUp(self) -> None:
        self.model = Poisson(1.1, 2.1)

    def test_printed_table_contains_rows(self) -> None:
        """The printed grid contains all three rows and the probabilities."""
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            self.model.print_probability_table_goal_draws()
        output = buffer.getvalue()
        self.assertIn("Home to score", output)
        self.assertIn("Away to score", output)
        self.assertIn("Draw cor. score", output)
        self.assertIn("33.29%", output)  # P(0 goals) = e^-1.1

    def test_table_rows_are_independent_copies(self) -> None:
        """Mutating a returned table row does not affect the model."""
        table = self.model.probability_table_goal_draws
        self.assertIsNot(table, self.model.probability_table_goal_draws)
        original = table[0][0]
        table[0][0] = 99.0
        self.assertEqual(
            self.model.probability_table_goal_draws[0][0], original,
        )

    def test_get_opposite_odds_values(self) -> None:
        """Complementary fair odds follow from 1 / (1 - probability)."""
        cases = ((0.0, 1.0), (0.2, 1.25), (0.5, 2.0), (2 / 3, 3.0))
        for probability, expected in cases:
            with self.subTest(probability=probability):
                self.assertEqual(
                    Poisson.get_opposite_odds(probability), expected,
                )

    def test_get_opposite_odds_rejects_invalid_values(self) -> None:
        """Only probabilities in [0, 1) are accepted."""
        for value in (
            -0.1, 1.0, 1.1, float("nan"), float("inf"), "0.5",
            None, 10 ** 400,
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    Poisson.get_opposite_odds(value)


if __name__ == '__main__':
    unittest.main()
