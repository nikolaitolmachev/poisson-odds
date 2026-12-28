"""Test odds corrected in 0.3.0."""

import unittest

from poisson_odds.poisson import Poisson


class TestPoissonRegressions(unittest.TestCase):
    """Check odds affected by quarter-line, truncation, and rounding fixes."""

    def test_high_scores_are_not_truncated(self) -> None:
        """Scores beyond 11 goals count: moneyline for 8:1-quality teams."""
        odds = Poisson(8.0, 1.0).moneyline
        self.assertEqual(
            (odds.odds_home, odds.odds_draw, odds.odds_away),
            (1.009, 164.668, 384.245),
        )

    def test_handicap_minus_7(self) -> None:
        """Handicap -7.0 for an 8:1-quality favourite."""
        handicaps = Poisson(8.0, 1.0).calculate_handicap_odds_by_poisson()
        self.assertIn(-7.0, handicaps)
        self.assertEqual(handicaps[-7.0].odds_home, 2.082)
        self.assertEqual(handicaps[-7.0].odds_away, 1.924)

    def test_quarter_handicap_not_averaged(self) -> None:
        """Handicap -7.25 is priced from settlement probabilities, not by
        averaging the -7.0 and -7.5 odds."""
        handicaps = Poisson(8.0, 1.0).calculate_handicap_odds_by_poisson()
        self.assertIn(-7.25, handicaps)
        self.assertEqual(handicaps[-7.25].odds_home, 2.242)
        self.assertEqual(handicaps[-7.25].odds_away, 1.805)

    def test_deep_handicap_lines_reappear(self) -> None:
        """Handicap -8.5 exists once high scores are modeled."""
        handicaps = Poisson(8.0, 1.0).calculate_handicap_odds_by_poisson()
        self.assertIn(-8.5, handicaps)
        self.assertEqual(handicaps[-8.5].odds_home, 3.379)
        self.assertEqual(handicaps[-8.5].odds_away, 1.42)

    def test_quarter_total_not_averaged(self) -> None:
        """Under 1.25 for a 1.4:1.1 match is priced from settlement
        probabilities, not by averaging Under 1.0 and Under 1.5 odds."""
        totals = Poisson(1.4, 1.1).calculate_total_odds_by_poisson()
        self.assertIn(1.25, totals)
        self.assertEqual(totals[1.25].odds_over, 1.259)
        self.assertEqual(totals[1.25].odds_under, 4.859)

    def test_high_totals(self) -> None:
        """Totals 8.5 and 10.5 for 4.5:4.5-quality teams."""
        totals = Poisson(4.5, 4.5).calculate_total_odds_by_poisson()
        self.assertEqual(totals[8.5].odds_over, 1.837)
        self.assertEqual(totals[8.5].odds_under, 2.195)
        self.assertEqual(totals[10.5].odds_over, 3.401)
        self.assertEqual(totals[10.5].odds_under, 1.416)

    def test_no_intermediate_rounding(self) -> None:
        """Draw odds derive from unrounded probabilities for 5.0:5.0 teams."""
        odds = Poisson(5.0, 5.0).moneyline
        self.assertEqual(odds.odds_draw, 7.823)


if __name__ == '__main__':
    unittest.main()
