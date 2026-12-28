"""Test the settlement probability API and the fair-odds identity."""

import math
import unittest

from poisson_odds.bookmaker_handicap import BookmakerHandicap
from poisson_odds.bookmaker_total import BookmakerTotal
from poisson_odds.poisson import Poisson
from poisson_odds.settlement import SettlementProbabilities

from tests.market_helpers import expected_profit, market_sides, win_share


def _direct_profit(adjusted: float, odds: float) -> float:
    """Return the profit of one unit staked at the given odds."""
    if adjusted > 0:
        return odds - 1.0
    if adjusted == 0:
        return 0.0
    return -1.0


def _market_settlements(
    model: Poisson,
    market: dict[float, BookmakerHandicap | BookmakerTotal],
) -> list[tuple[float, str, float, SettlementProbabilities]]:
    settlements: list[tuple[float, str, float, SettlementProbabilities]] = []
    for line, entry in market.items():
        if isinstance(entry, BookmakerHandicap):
            calculate = model.calculate_handicap_settlement_probabilities
        else:
            calculate = model.calculate_total_settlement_probabilities
        for selection, odds in market_sides(entry):
            settlements.append(
                (line, selection, odds, calculate(line, selection)),
            )
    return settlements


class TestSettlementProbabilities(unittest.TestCase):

    def test_five_outcomes_sum_to_1(self) -> None:
        """Sum of the five mutually exclusive outcomes is 1 for every
        market, line type, and selection."""
        cases = (
            (1.1, 2.1), (3.2, 3.2), (8.0, 1.0),
        )
        for home, away in cases:
            model = Poisson(home, away)
            handicap_lines = (0.0, 0.25, -0.75, 1.0, 1.25, -2.5, 2.75)
            total_lines = (0.5, 2.0, 2.25, 3.75, 4.0)
            markets = (
                (
                    model.calculate_handicap_settlement_probabilities,
                    handicap_lines,
                    ("home", "away"),
                ),
                (
                    model.calculate_total_settlement_probabilities,
                    total_lines,
                    ("over", "under"),
                ),
            )
            for calculate, lines, selections in markets:
                for line in lines:
                    for selection in selections:
                        with self.subTest(
                            home=home, away=away, line=line,
                            selection=selection,
                        ):
                            settlement = calculate(line, selection)
                            total = (
                                settlement.full_win + settlement.half_win
                                + settlement.push + settlement.half_loss
                                + settlement.full_loss
                            )
                            self.assertAlmostEqual(
                                total, 1.0, delta=1e-9,
                            )

    def test_quarter_total_matches_hand_calculation(self) -> None:
        """Under 1.25 is a split of Under 1.0 (push on 1 goal) and
        Under 1.5 (win on 1 goal), so one goal is a half win."""
        model = Poisson(1.4, 1.1)
        settlement = model.calculate_total_settlement_probabilities(
            1.25, "under",
        )
        goal_0 = math.exp(-2.5)
        goal_1 = 2.5 * math.exp(-2.5)
        self.assertAlmostEqual(settlement.full_win, goal_0, places=12)
        self.assertAlmostEqual(settlement.half_win, goal_1, places=12)
        self.assertEqual(settlement.push, 0.0)
        self.assertEqual(settlement.half_loss, 0.0)
        # full loss differs from 1 - P(0) - P(1) only by the omitted tail,
        # which stays below TAIL_PROBABILITY_TOLERANCE
        self.assertAlmostEqual(
            settlement.full_loss, 1.0 - goal_0 - goal_1, delta=1e-9,
        )
        # fair odds (2 - P(1)) / (P(0) + P(<=1))
        self.assertAlmostEqual(settlement.fair_odds, 4.858886204757, places=9)

    def test_zero_handicap_outcomes(self) -> None:
        """Handicap 0 has no half outcomes: win, draw, or loss."""
        model = Poisson(1.1, 2.1)
        settlement = model.calculate_handicap_settlement_probabilities(
            0.0, "home",
        )
        self.assertAlmostEqual(settlement.full_win, 0.191428092104, places=9)
        self.assertEqual(settlement.half_win, 0.0)
        self.assertAlmostEqual(settlement.push, 0.205471420852, places=9)
        self.assertEqual(settlement.half_loss, 0.0)
        self.assertAlmostEqual(settlement.full_loss, 0.603100487030, places=9)

    def test_minus_quarter_handicap_half_win(self) -> None:
        """Handicap -1.75 wins fully by 3+, wins half by 2, loses otherwise:
        win by 2 pushes the -2 sub-bet and wins the -1.5 sub-bet."""
        model = Poisson(1.5, 0.7)
        settlement = model.calculate_handicap_settlement_probabilities(
            -1.75, "home",
        )
        self.assertAlmostEqual(settlement.full_win, 0.120133038394, places=9)
        self.assertAlmostEqual(settlement.half_win, 0.174427482957, places=9)
        self.assertEqual(settlement.push, 0.0)
        self.assertEqual(settlement.half_loss, 0.0)
        self.assertAlmostEqual(settlement.full_loss, 0.705439478642, places=9)

    def test_fair_odds_is_none_when_win_impossible(self) -> None:
        """A bet that can never win has no fair odds and is not priced in
        the public ladders. An Under bet on a negative total still loses
        half the stake when a scoreless match pushes the Under 0 sub-bet."""
        model = Poisson(1.5, 0.7)
        settlement = model.calculate_total_settlement_probabilities(
            -0.25, "under",
        )
        self.assertIsNone(settlement.fair_odds)
        self.assertEqual(settlement.full_win, 0.0)
        self.assertEqual(settlement.half_win, 0.0)
        self.assertEqual(settlement.push, 0.0)
        self.assertNotIn(-0.25, model.calculate_total_odds_by_poisson())
        self.assertIsNone(
            SettlementProbabilities(0.0, 0.0, 1.0, 0.0, 0.0).fair_odds,
        )

    def test_zero_expected_profit_by_direct_score_settlement(self) -> None:
        """Settle every possible score explicitly (without the library's
        settlement classification) and check zero expected profit at the
        fair odds."""
        configs = (
            ("handicap", "home", -1.75),
            ("handicap", "away", 0.25),
            ("handicap", "home", 0.0),
            ("total", "under", 1.25),
            ("total", "over", 2.25),
            ("total", "over", 2.5),
        )
        for home, away in ((1.4, 1.1), (3.2, 3.2)):
            model = Poisson(home, away)
            rows = model.probability_table_goal_draws
            for market, selection, line in configs:
                with self.subTest(home=home, away=away, market=market,
                                  selection=selection, line=line):
                    if market == "handicap":
                        settlement = (
                            model.calculate_handicap_settlement_probabilities(
                                line, selection,
                            )
                        )
                    else:
                        settlement = (
                            model.calculate_total_settlement_probabilities(
                                line, selection,
                            )
                        )
                    odds = settlement.fair_odds
                    self.assertIsNotNone(odds)
                    expected_profit_ = 0.0
                    for i, home_probability in enumerate(rows[0]):
                        for j, away_probability in enumerate(rows[1]):
                            if market == "handicap":
                                adjusted = i - j + line
                            else:
                                adjusted = i + j - line
                            if selection in ("away", "under"):
                                adjusted = -adjusted
                            if line % 0.5:
                                profits = [
                                    _direct_profit(adjusted + offset, odds)
                                    for offset in (-0.25, 0.25)
                                ]
                                profit = sum(profits) / 2
                            else:
                                profit = _direct_profit(adjusted, odds)
                            expected_profit_ += (
                                home_probability * away_probability * profit
                            )
                    self.assertAlmostEqual(expected_profit_, 0.0, delta=1e-9)

    def test_quarter_line_odds_equal_split_bets(self) -> None:
        """A quarter line is two half-stake sub-bets, so its fair odds equal
        (2 - push1 - push2) / (win1 + win2), using the adjacent half
        lines."""
        model = Poisson(3.2, 3.2)
        for market in ("handicap", "total"):
            if market == "handicap":
                calculate = model.calculate_handicap_settlement_probabilities
                selections = ("home", "away")
            else:
                calculate = model.calculate_total_settlement_probabilities
                selections = ("over", "under")
            for line in (-1.25, 0.25, 0.75, 2.25):
                for selection in selections:
                    with self.subTest(
                        market=market, line=line, selection=selection,
                    ):
                        quarter = calculate(line, selection)
                        lower = calculate(line - 0.25, selection)
                        upper = calculate(line + 0.25, selection)
                        lower_share = win_share(lower)
                        upper_share = win_share(upper)
                        if lower_share <= 0.0 or upper_share <= 0.0:
                            # The identity denominator degenerates; the
                            # quarter line itself may still be priceable.
                            continue
                        expected = (2.0 - lower.push - upper.push) / (
                            lower_share + upper_share
                        )
                        self.assertAlmostEqual(
                            quarter.fair_odds, expected, delta=1e-9,
                        )

    def test_ladder_odds_match_settlement_odds(self) -> None:
        """Public odds are the settlement fair odds rounded to 3 decimals."""
        model = Poisson(1.1, 2.1)
        for market in (
            model.calculate_handicap_odds_by_poisson(),
            model.calculate_total_odds_by_poisson(),
        ):
            for line, selection, odds, settlement in _market_settlements(
                model, market,
            ):
                with self.subTest(line=line, selection=selection):
                    self.assertEqual(odds, round(settlement.fair_odds, 3))

    def test_zero_expected_profit_at_public_odds(self) -> None:
        """A bet at the public odds has zero expected profit up to the
        output rounding of 3 decimals."""
        for home, away in ((1.1, 2.1), (3.2, 3.2)):
            model = Poisson(home, away)
            for market in (
                model.calculate_handicap_odds_by_poisson(),
                model.calculate_total_odds_by_poisson(),
            ):
                for line, selection, odds, settlement in (
                    _market_settlements(model, market)
                ):
                    with self.subTest(home=home, away=away, line=line,
                                      selection=selection):
                        self.assertAlmostEqual(
                            expected_profit(settlement, odds), 0.0, delta=2e-3,
                        )

    def test_extreme_lines_have_no_artificial_odds(self) -> None:
        """No fallback odds: every returned value is finite and below one
        million."""
        model = Poisson(8.0, 1.0)
        moneyline = model.moneyline
        for odds in (
            moneyline.odds_home, moneyline.odds_draw, moneyline.odds_away,
        ):
            self.assertLess(odds, 1e6)
            self.assertGreaterEqual(odds, 1.0)
        for market in (
            model.calculate_handicap_odds_by_poisson(),
            model.calculate_total_odds_by_poisson(),
        ):
            for entry in market.values():
                for _, odds in market_sides(entry):
                    self.assertLess(odds, 1e6)
                    self.assertGreaterEqual(odds, 1.0)

    def test_tiny_qualities_moneyline(self) -> None:
        """Almost scoreless teams: the draw dominates the moneyline."""
        odds = Poisson(0.001, 0.001).moneyline
        self.assertEqual(
            (odds.odds_home, odds.odds_draw, odds.odds_away),
            (1001.501, 1.002, 1001.501),
        )

    def test_invalid_lines_are_rejected(self) -> None:
        """Only finite multiples of 0.25 are accepted as lines."""
        model = Poisson(1.5, 0.7)
        markets = (
            (model.calculate_handicap_settlement_probabilities, "home"),
            (model.calculate_total_settlement_probabilities, "over"),
        )
        for line in (0.3, float("inf"), float("nan"), "1", None):
            for calculate, selection in markets:
                with self.subTest(line=line, selection=selection):
                    with self.assertRaisesRegex(ValueError, "^Line must be"):
                        calculate(line, selection)

    def test_invalid_selections_are_rejected(self) -> None:
        """Only documented selections are accepted."""
        model = Poisson(1.5, 0.7)
        with self.assertRaisesRegex(ValueError, "'home' or 'away'"):
            model.calculate_handicap_settlement_probabilities(0.5, "draw")
        with self.assertRaisesRegex(ValueError, "'over' or 'under'"):
            model.calculate_total_settlement_probabilities(2.5, "higher")


if __name__ == '__main__':
    unittest.main()
