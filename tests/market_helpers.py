"""Shared odds and settlement helpers for market tests."""

from poisson_odds.bookmaker_handicap import BookmakerHandicap
from poisson_odds.bookmaker_total import BookmakerTotal
from poisson_odds.settlement import SettlementProbabilities


def market_sides(
    entry: BookmakerHandicap | BookmakerTotal,
) -> tuple[tuple[str, float], tuple[str, float]]:
    if isinstance(entry, BookmakerHandicap):
        return ("home", entry.odds_home), ("away", entry.odds_away)
    return ("over", entry.odds_over), ("under", entry.odds_under)


def win_share(settlement: SettlementProbabilities) -> float:
    return settlement.full_win + settlement.half_win / 2


def expected_profit(settlement: SettlementProbabilities, odds: float) -> float:
    stake_at_risk = 1.0 - settlement.push - (
        settlement.half_win + settlement.half_loss
    ) / 2
    return odds * win_share(settlement) - stake_at_risk
