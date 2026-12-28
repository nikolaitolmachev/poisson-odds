import math
import numbers
from dataclasses import dataclass

HOME = "home"
AWAY = "away"
OVER = "over"
UNDER = "under"

_WIN = 1
_PUSH = 0
_LOSE = -1


@dataclass(frozen=True)
class SettlementProbabilities:
    """Represents settlement probabilities of one unit staked on a line.

    Quarter lines settle as two half-stake sub-bets on the adjacent half
    lines, so an outcome can win or lose half of the stake. The five
    probabilities sum to approximately 1 because of score truncation and
    floating-point rounding.

    Attributes:
        full_win: Probability of winning the whole stake.
        half_win: Probability of winning half of the stake.
        push: Probability of the whole stake being returned.
        half_loss: Probability of losing half of the stake.
        full_loss: Probability of losing the whole stake.
    """

    full_win: float
    half_win: float
    push: float
    half_loss: float
    full_loss: float

    @property
    def fair_odds(self) -> float | None:
        """Return decimal odds with zero expected profit for this bet.

        Returns:
            Decimal odds, or None if the bet can never win.
        """
        win_share = self.full_win + self.half_win / 2
        if win_share <= 0.0:
            return None
        stake_at_risk = 1.0 - self.push - (self.half_win + self.half_loss) / 2
        return stake_at_risk / win_share


def _comparison_outcome(comparison: int) -> int:
    """Return the sign of a comparison: 1, 0, or -1."""
    return (comparison > 0) - (comparison < 0)


def _line_in_quarters(line: float) -> int:
    """Validate a betting line and return it in quarter units.

    Raises:
        ValueError: If the line is not a finite real multiple of 0.25.
    """
    if not isinstance(line, numbers.Real):
        raise ValueError(f"Line must be a real number, got {line!r}.")
    try:
        line = float(line)
    except (OverflowError, ValueError):
        raise ValueError("Line must be a finite real number.") from None
    line_quarters = line * 4
    if not math.isfinite(line_quarters):
        raise ValueError(f"Line must be finite, got {line!r}.")
    rounded = round(line_quarters)
    if abs(line_quarters - rounded) > 1e-9:
        raise ValueError(f"Line must be a multiple of 0.25, got {line!r}.")
    return rounded


def _settle(
    distribution: dict[int, float],
    line_quarters: int,
    outcome_sign: int,
    line_sign: int,
) -> SettlementProbabilities:
    """Calculate settlement probabilities for a line and a score
    distribution.

    Args:
        distribution: Probability of each integer score value (goal
            difference for handicaps, total goals for totals).
        line_quarters: The line in quarter units.
        outcome_sign: 1 when the score is above the line, -1 when it is
            below.
        line_sign: 1 when the line is added to the score, -1 when it is
            subtracted.

    Returns:
        Settlement outcome probabilities of one unit staked on the line.
    """
    full_win = half_win = push = half_loss = full_loss = 0.0
    if line_quarters % 2 == 0:
        # Whole or half line: one sub-bet of the full stake.
        for variable, probability in distribution.items():
            comparison = (
                outcome_sign * 4 * variable + line_sign * line_quarters
            )
            outcome = _comparison_outcome(comparison)
            if outcome == _WIN:
                full_win += probability
            elif outcome == _PUSH:
                push += probability
            else:
                full_loss += probability
        return SettlementProbabilities(full_win, 0.0, push, 0.0, full_loss)
    for variable, probability in distribution.items():
        variable_quarters = outcome_sign * 4 * variable
        lower_outcome = _comparison_outcome(
            variable_quarters + line_sign * (line_quarters - 1),
        )
        upper_outcome = _comparison_outcome(
            variable_quarters + line_sign * (line_quarters + 1),
        )
        if lower_outcome == _WIN and upper_outcome == _WIN:
            full_win += probability
        elif lower_outcome == _LOSE and upper_outcome == _LOSE:
            full_loss += probability
        elif _LOSE in (lower_outcome, upper_outcome):
            half_loss += probability
        elif _PUSH in (lower_outcome, upper_outcome):
            half_win += probability
        else:
            # Adjacent sub-lines differ by 0.5, so both cannot push.
            push += probability
    return SettlementProbabilities(
        full_win, half_win, push, half_loss, full_loss,
    )


def handicap_settlement(
    margin_distribution: dict[int, float], line: float, selection: str,
) -> SettlementProbabilities:
    """Return settlement outcome probabilities for a handicap bet.

    Args:
        margin_distribution: Probability of each integer goal difference
            (home goals minus away goals).
        line: Handicap line applied to the home team; a negative line means
            the home team gives goals. The away team receives the opposite
            line.
        selection: "home" or "away".

    Returns:
        Settlement outcome probabilities of one unit staked on the line.

    Raises:
        ValueError: If the line is not a multiple of 0.25 or the selection
            is unknown.
    """
    line_quarters = _line_in_quarters(line)
    if selection == HOME:
        return _settle(
            margin_distribution, line_quarters, outcome_sign=1, line_sign=1,
        )
    if selection == AWAY:
        return _settle(
            margin_distribution, line_quarters, outcome_sign=-1, line_sign=-1,
        )
    raise ValueError(f"Selection must be '{HOME}' or '{AWAY}', got {selection!r}.")


def total_settlement(
    total_distribution: dict[int, float], line: float, selection: str,
) -> SettlementProbabilities:
    """Return settlement outcome probabilities for a total goals bet.

    Args:
        total_distribution: Probability of each integer total goals value.
        line: Total goals line.
        selection: "over" or "under".

    Returns:
        Settlement outcome probabilities of one unit staked on the line.

    Raises:
        ValueError: If the line is not a multiple of 0.25 or the selection
            is unknown.
    """
    line_quarters = _line_in_quarters(line)
    if selection == OVER:
        return _settle(
            total_distribution, line_quarters, outcome_sign=1, line_sign=-1,
        )
    if selection == UNDER:
        return _settle(
            total_distribution, line_quarters, outcome_sign=-1, line_sign=1,
        )
    raise ValueError(f"Selection must be '{OVER}' or '{UNDER}', got {selection!r}.")
