"""Test betting line filtering by minimum odds."""

import unittest

from poisson_odds.bookmaker_handicap import BookmakerHandicap
from poisson_odds.bookmaker_total import BookmakerTotal
from poisson_odds.poisson import Poisson


class TestLineFiltering(unittest.TestCase):
    def test_filter_keeps_lines_at_the_inclusive_boundary(self) -> None:
        """A line whose odds equal exactly 1.25 is kept; 1.2499 is not."""
        kept = BookmakerHandicap(1.0, 1.25, 4.0)
        dropped = BookmakerHandicap(2.0, 1.2499, 4.0)
        self.assertEqual(
            BookmakerHandicap.get_only_meaningful_lines([kept, dropped]),
            [kept],
        )
        kept_total = BookmakerTotal(1.0, 1.25, 4.0)
        dropped_total = BookmakerTotal(2.0, 1.2499, 4.0)
        self.assertEqual(
            BookmakerTotal.get_only_meaningful_lines(
                [kept_total, dropped_total],
            ),
            [kept_total],
        )

    def test_boundary_line_is_returned(self) -> None:
        """A naturally rounded-to-1.25 side keeps its line in the ladder."""
        handicaps = Poisson(1.5, 0.7).calculate_handicap_odds_by_poisson()
        self.assertEqual(handicaps[0.25].odds_home, 1.25)


if __name__ == '__main__':
    unittest.main()
