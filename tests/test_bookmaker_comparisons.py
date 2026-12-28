"""Test ordering comparisons of bookmaker lines."""

import unittest

from poisson_odds.bookmaker_handicap import BookmakerHandicap
from poisson_odds.bookmaker_total import BookmakerTotal


class TestBookmakerComparisons(unittest.TestCase):
    def test_handicap_lines_order_by_line(self) -> None:
        """__lt__ and __gt__ order handicaps by their line value."""
        first = BookmakerHandicap(-1.0, 2.0, 2.0)
        second = BookmakerHandicap(1.0, 2.0, 2.0)
        self.assertLess(first, second)
        self.assertGreater(second, first)

    def test_total_lines_order_by_line(self) -> None:
        """__lt__ and __gt__ order totals by their line value."""
        first = BookmakerTotal(2.0, 2.0, 2.0)
        second = BookmakerTotal(2.5, 2.0, 2.0)
        self.assertLess(first, second)
        self.assertGreater(second, first)


if __name__ == '__main__':
    unittest.main()
