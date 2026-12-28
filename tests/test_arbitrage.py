"""Test two-sided absence of arbitrage in moneyline, totals, and handicaps."""

import unittest
from collections.abc import Callable

from poisson_odds.bookmaker_handicap import BookmakerHandicap
from poisson_odds.bookmaker_total import BookmakerTotal
from poisson_odds.poisson import Poisson
from poisson_odds.settlement import SettlementProbabilities

from tests.market_helpers import expected_profit, market_sides


class TestPoissonArbitrage(unittest.TestCase):
    TOLERANCE = 2e-3  # accounts for 3-decimal odds rounding

    def _check_market(
        self,
        lines: dict[float, BookmakerHandicap | BookmakerTotal],
        settlement_for: Callable[[float, str], SettlementProbabilities],
    ) -> None:
        for line, entry in lines.items():
            sides = market_sides(entry)
            with self.subTest(line=line):
                booksum = sum(1 / odds for _, odds in sides)
                self.assertAlmostEqual(booksum, 1.0, delta=self.TOLERANCE)
                for selection, odds in sides:
                    settlement = settlement_for(line, selection)
                    self.assertAlmostEqual(
                        expected_profit(settlement, odds),
                        0.0,
                        delta=self.TOLERANCE,
                    )

    def test_no_arbitrage_in_moneyline(self) -> None:
        """The moneyline booksum equals 1 up to the odds rounding."""
        for home, away in ((1.15, 1.88), (3.2, 3.2), (8.0, 1.0)):
            with self.subTest(home=home, away=away):
                odds = Poisson(home, away).moneyline
                booksum = (
                    1 / odds.odds_home + 1 / odds.odds_draw
                    + 1 / odds.odds_away
                )
                self.assertAlmostEqual(booksum, 1.0, delta=self.TOLERANCE)

    def test_no_arbitrage_in_totals(self) -> None:
        """Totals booksum equals 1 up to rounding and EV is zero."""
        for home, away in ((1.15, 1.88), (3.2, 3.2), (8.0, 1.0)):
            with self.subTest(home=home, away=away):
                model = Poisson(home, away)
                self._check_market(
                    model.calculate_total_odds_by_poisson(),
                    model.calculate_total_settlement_probabilities,
                )

    def test_no_arbitrage_in_handicaps(self) -> None:
        """Handicap booksum equals 1 up to rounding and EV is zero."""
        for home, away in ((1.15, 1.88), (3.2, 3.2), (8.0, 1.0)):
            with self.subTest(home=home, away=away):
                model = Poisson(home, away)
                self._check_market(
                    model.calculate_handicap_odds_by_poisson(),
                    model.calculate_handicap_settlement_probabilities,
                )


if __name__ == '__main__':
    unittest.main()
