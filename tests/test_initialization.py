"""Test Poisson initialization and input validation."""

import unittest
import warnings

from poisson_odds.poisson import Poisson


class TestPoissonInitialization(unittest.TestCase):

    def test_valid_initialization(self) -> None:
        """Checks that the class was successfully initialized with correct values."""
        model = Poisson(quality_team_a=1.12, quality_team_b=1.48)
        self.assertIsNotNone(model.probability_table_goal_draws)
        self.assertIsNotNone(model.moneyline)

    def test_invalid_quality_type(self) -> None:
        """Checks that passing invalid data raises a ValueError."""
        with self.assertRaises(ValueError):
            # noinspection PyTypeChecker
            Poisson(quality_team_a="abc", quality_team_b=1.48)

    def test_negative_quality(self) -> None:
        """Checks that passing a negative value raises a ValueError."""
        with self.assertRaises(ValueError):
            Poisson(quality_team_a=1.75, quality_team_b=-1.38)

    def test_positive_numeric_qualities(self) -> None:
        """Accept positive integers and finite floats in either position."""
        for home, away in ((1, 2), (1.5, 2), (1, 2.5), (1.5, 2.5)):
            with self.subTest(home=home, away=away):
                model = Poisson(home, away)
                self.assertIsNotNone(model.moneyline)

    def test_nonpositive_qualities(self) -> None:
        """Reject zero and negative qualities for either team."""
        for value in (0, 0.0, -1, -0.5):
            for home, away in ((value, 1.0), (1.0, value)):
                with self.subTest(home=home, away=away):
                    with self.assertRaises(ValueError):
                        Poisson(home, away)

    def test_nonfinite_qualities(self) -> None:
        """Reject NaN and both infinities for either team."""
        for value in (float("nan"), float("inf"), float("-inf")):
            for home, away in ((value, 1.0), (1.0, value)):
                with self.subTest(home=home, away=away):
                    with self.assertRaisesRegex(
                        ValueError, "positive and finite",
                    ):
                        Poisson(home, away)

    def test_boolean_qualities(self) -> None:
        """Preserve acceptance of True and rejection of False."""
        for home, away in ((True, 1.0), (1.0, True), (True, True)):
            with self.subTest(home=home, away=away):
                model = Poisson(home, away)
                self.assertIsNotNone(model.moneyline)
        for home, away in ((False, 1.0), (1.0, False)):
            with self.subTest(home=home, away=away):
                with self.assertRaises(ValueError):
                    Poisson(home, away)

    def test_integer_too_large_for_float(self) -> None:
        """Reject huge integers with ValueError rather than OverflowError."""
        for value in (10 ** 400, 10 ** 1000):
            for home, away in ((value, 1.0), (1.0, value)):
                with self.subTest(home=home, away=away):
                    with self.assertRaisesRegex(
                        ValueError, "must be finite",
                    ):
                        Poisson(home, away)

    def test_quality_at_limit_is_accepted(self) -> None:
        """Accept expected goals up to the supported maximum."""
        model = Poisson(100.0, 100.0)
        self.assertIsNotNone(model.moneyline)

    def test_very_small_qualities_are_supported(self) -> None:
        """Tiny positive qualities initialize: the draw is a near-certainty
        and win odds are huge but finite."""
        model = Poisson(1e-12, 1e-12)
        odds = model.moneyline
        self.assertEqual(odds.odds_draw, 1.0)
        self.assertGreater(odds.odds_home, 1e11)
        self.assertEqual(odds.odds_away, odds.odds_home)
        self.assertIsNotNone(model.calculate_handicap_odds_by_poisson())
        self.assertIsNotNone(model.calculate_total_odds_by_poisson())

    def test_quality_above_limit_is_rejected(self) -> None:
        """Reject expected goals beyond the supported maximum."""
        for home, away in ((100.5, 1.0), (1.0, 100.5)):
            with self.subTest(home=home, away=away):
                with self.assertRaisesRegex(ValueError, "must not exceed"):
                    Poisson(home, away)

    def test_no_warning_for_large_qualities(self) -> None:
        """Large but supported qualities do not emit warnings."""
        for home, away in ((5.0, 5.0), (6.0, 4.5), (100.0, 100.0)):
            with self.subTest(home=home, away=away):
                with warnings.catch_warnings():
                    warnings.simplefilter("error")
                    Poisson(home, away)


if __name__ == '__main__':
    unittest.main()
