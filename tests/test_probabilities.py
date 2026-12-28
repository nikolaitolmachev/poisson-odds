"""Test probabilities and reference odds."""

import unittest
from itertools import pairwise

from poisson_odds.poisson import Poisson


class TestPoissonProbabilities(unittest.TestCase):
    def setUp(self) -> None:
        self.model = Poisson(quality_team_a=1.5, quality_team_b=0.7)

    def test_moneyline_odds(self) -> None:
        """Check that home win odds are no higher than away win odds."""
        moneyline_odds = self.model.moneyline
        self.assertLessEqual(moneyline_odds.odds_home, moneyline_odds.odds_away)

    def test_moneyline_reference_odds(self) -> None:
        """Match moneyline odds verified against an independent calculation."""
        cases = (
            (1.1, 2.1, (5.224, 4.867, 1.658)),
            (1.5, 0.7, (1.771, 3.824, 5.754)),
            (3.05, 3.25, (2.578, 6.174, 2.222)),
            (4.0, 4.0, (2.335, 6.972, 2.335)),
            (8.0, 1.0, (1.009, 164.668, 384.245)),
            (1.0, 8.0, (384.245, 164.668, 1.009)),
        )
        for home, away, expected in cases:
            with self.subTest(home=home, away=away):
                odds = Poisson(home, away).moneyline
                self.assertEqual(
                    (odds.odds_home, odds.odds_draw, odds.odds_away), expected,
                )

    def test_probability_table_sums_to_1(self) -> None:
        """Checks that the marginal probability rows of the adaptive score
        range sum to 1; the omitted Poisson tail stays below the tolerance."""
        for home, away in (
            (0.001, 0.001), (1.5, 0.7), (3.5, 3.5), (5.0, 5.0),
            (8.0, 1.0), (30.0, 1.5), (100.0, 100.0),
        ):
            with self.subTest(home=home, away=away):
                rows = Poisson(home, away).probability_table_goal_draws
                for row in (rows[0], rows[1]):
                    self.assertAlmostEqual(sum(row), 1.0, delta=1e-9)

    def test_draw_probability_matches_closed_form(self) -> None:
        """Match the draw probability of the independent Poisson model
        against exp(-(a+b)) * I0(2*sqrt(a*b))."""
        cases = ((1.5, 0.7, 0.261493545256), (3.2, 3.2, 0.161107317550))
        for home, away, expected in cases:
            with self.subTest(home=home, away=away):
                rows = Poisson(home, away).probability_table_goal_draws
                self.assertAlmostEqual(sum(rows[2]), expected, places=10)

    def test_total_odds(self) -> None:
        """Checks that the Total "over" increases, and the Total "under" decreases
        as the Total increases (... 2.5, 2.75, 3.00, 3.25 ...). Note: compares odds."""

        totals = self.model.calculate_total_odds_by_poisson()
        for lower, upper in pairwise(totals.values()):
            self.assertLessEqual(lower.odds_over, upper.odds_over)
            self.assertGreaterEqual(lower.odds_under, upper.odds_under)

    def test_total_reference_odds(self) -> None:
        """Match total odds, including quarter lines, verified against an
        independent settlement-based calculation."""
        cases = (
            (1.1, 2.1, (
                (2.25, 1.444, 3.25),
                (2.5, 1.613, 2.632),
                (3.0, 1.956, 2.046),
                (3.25, 2.236, 1.809),
                (3.5, 2.516, 1.66),
            )),
            (1.5, 0.7, (
                (1.5, 1.549, 2.82),
                (2.0, 1.94, 2.064),
                (2.25, 2.295, 1.772),
            )),
            (3.05, 3.25, (
                (4.5, 1.328, 4.05),
                (6.0, 1.903, 2.108),
                (6.25, 2.083, 1.923),
            )),
            (4.0, 4.0, (
                (7.5, 1.828, 2.208),
                (8.0, 2.112, 1.9),
                (8.25, 2.283, 1.779),
            )),
            (4.5, 4.5, (
                (8.5, 1.837, 2.195),
                (10.5, 3.401, 1.416),
            )),
            (1.4, 1.1, (
                (1.25, 1.259, 4.859),
            )),
        )
        for home, away, lines in cases:
            totals = Poisson(home, away).calculate_total_odds_by_poisson()
            for line, over, under in lines:
                with self.subTest(home=home, away=away, line=line):
                    self.assertIn(line, totals)
                    total = totals[line]
                    self.assertEqual(total.line, line)
                    self.assertEqual(
                        (total.odds_over, total.odds_under), (over, under),
                    )

    def test_handicap_odds(self) -> None:
        """Compare both sides on selected lines from the returned handicaps."""
        all_handicaps = self.model.calculate_handicap_odds_by_poisson()

        # Giving 1.75 or 1.0 goals makes the home side the underdog.
        handi_minus_1_75 = all_handicaps.get(-1.75)
        self.assertGreater(handi_minus_1_75.odds_home, handi_minus_1_75.odds_away)

        handi_minus_1 = all_handicaps.get(-1)
        self.assertGreater(handi_minus_1.odds_home, handi_minus_1.odds_away)

        # A home bet at -0.5 wins exactly when the home team wins.
        handi_minus_0_5 = all_handicaps.get(-0.5)
        self.assertEqual(handi_minus_0_5.odds_home, self.model.moneyline.odds_home)

        # The home team is favored at 0.0 and +0.25.
        handi_0 = all_handicaps.get(0.0)
        self.assertLess(handi_0.odds_home, handi_0.odds_away)

        handi_plus_0_25 = all_handicaps.get(0.25)
        self.assertLess(handi_plus_0_25.odds_home, handi_plus_0_25.odds_away)

    def test_handicap_reference_odds(self) -> None:
        """Match handicap odds, including quarter lines, verified against an
        independent settlement-based calculation."""
        cases = (
            (1.1, 2.1, (
                (0.0, 4.151, 1.317),
                (0.25, 3.05, 1.488),
                (0.5, 2.52, 1.658),
                (1.0, 1.938, 2.066),
                (1.25, 1.727, 2.376),
            )),
            (1.5, 0.7, (
                (-1.5, 3.395, 1.418),
                (-1.0, 2.478, 1.677),
                (-1.25, 2.936, 1.516),
            )),
            (3.05, 3.25, (
                (-0.5, 2.578, 1.634),
                (0.0, 2.16, 1.862),
                (0.25, 1.96, 2.042),
            )),
            (4.0, 4.0, (
                (-2.0, 4.831, 1.261),
                (0.0, 2.0, 2.0),
                (2.0, 1.261, 4.831),
            )),
            (8.0, 1.0, (
                (-8.5, 3.379, 1.42),
                (-7.5, 2.401, 1.714),
                (-7.25, 2.242, 1.805),
                (-7.0, 2.082, 1.924),
                (-6.75, 1.933, 2.072),
            )),
            (1.0, 8.0, (
                (7.5, 1.714, 2.401),
                (7.0, 1.924, 2.082),
                (6.75, 2.072, 1.933),
            )),
        )
        for home, away, lines in cases:
            handicaps = (
                Poisson(home, away).calculate_handicap_odds_by_poisson()
            )
            for line, home_odds, away_odds in lines:
                with self.subTest(home=home, away=away, line=line):
                    self.assertIn(line, handicaps)
                    handicap = handicaps[line]
                    self.assertEqual(handicap.line, line)
                    self.assertEqual(
                        (handicap.odds_home, handicap.odds_away),
                        (home_odds, away_odds),
                    )

    def test_line_keys_are_floats(self) -> None:
        """Key every line by float regardless of line type."""
        model = Poisson(1.5, 0.7)
        for market in (
            model.calculate_handicap_odds_by_poisson(),
            model.calculate_total_odds_by_poisson(),
        ):
            for key in market:
                self.assertIsInstance(key, float)

    def test_low_odds_lines_are_filtered_out(self) -> None:
        """Exclude selected calculated lines with odds below the threshold."""
        cases = (
            (1.5, 0.7, (1.0, 3.5), (-2.0, 0.5)),
            (3.05, 3.25, (4.25, 8.5), (-2.0, 2.0)),
            (8.0, 1.0, (6.25, 11.5), (-9.5, -4.25)),
        )
        for home, away, total_lines, handicap_lines in cases:
            model = Poisson(home, away)
            totals = model.calculate_total_odds_by_poisson()
            handicaps = model.calculate_handicap_odds_by_poisson()
            for line in total_lines:
                with self.subTest(home=home, away=away, total=line):
                    self.assertNotIn(line, totals)
            for line in handicap_lines:
                with self.subTest(home=home, away=away, handicap=line):
                    self.assertNotIn(line, handicaps)

if __name__ == '__main__':
    unittest.main()
