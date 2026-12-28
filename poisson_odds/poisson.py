import math
import numbers

from tabulate import tabulate

import poisson_odds.consts as consts
from poisson_odds.bookmaker_handicap import BookmakerHandicap
from poisson_odds.bookmaker_moneyline import BookmakerMoneyline
from poisson_odds.bookmaker_total import BookmakerTotal
from poisson_odds.settlement import (
    AWAY,
    HOME,
    OVER,
    UNDER,
    SettlementProbabilities,
    handicap_settlement,
    total_settlement,
)


class Poisson:
    """Calculate betting odds from team qualities using the Poisson model."""

    # ==================== 1. INITIALIZATION & PROPERTIES ====================

    def __init__(self, quality_team_a: float, quality_team_b: float) -> None:
        """Initialize the probability table and moneyline odds.

        Args:
            quality_team_a: Positive expected goals for team A (the home
                team), at most MAX_QUALITY.
            quality_team_b: Positive expected goals for team B (the away
                team), at most MAX_QUALITY.

        Raises:
            ValueError: If either quality is not a positive finite number
                within the supported range.
        """
        self._quality_team_a: float = self._validate_quality(
            quality_team_a, "quality_team_a",
        )
        self._quality_team_b: float = self._validate_quality(
            quality_team_b, "quality_team_b",
        )
        # Keep half the tolerance per team and at least one goal to avoid
        # underflowing win probabilities for very small qualities.
        self._max_score: int = max(
            1,
            self._calculate_tail_cutoff(self._quality_team_a),
            self._calculate_tail_cutoff(self._quality_team_b),
        )
        self._probability_table_goal_draws: list[list[float]] = (
            self._create_probability_table()
        )
        home, draw, away = self._calculate_outcome_probabilities()
        self._moneyline: BookmakerMoneyline = BookmakerMoneyline(
            self._to_odds(home), self._to_odds(draw), self._to_odds(away),
        )
        self._margin_probabilities: dict[int, float] | None = None
        self._total_probabilities: dict[int, float] | None = None

    @property
    def probability_table_goal_draws(self) -> list[list[float]]:
        """Return home, away, and matching-score probability rows.

        The rows are copies; mutating them does not affect the model.
        """
        return [row.copy() for row in self._probability_table_goal_draws]

    @property
    def moneyline(self) -> BookmakerMoneyline:
        """Return the calculated moneyline odds (regulation time result)."""
        return self._moneyline

    @staticmethod
    def _validate_quality(value: float, name: str) -> float:
        """Validate an expected-goals value and return it as a float.

        Raises:
            ValueError: If the value is not a positive finite number within
                the supported range.
        """
        if not isinstance(value, numbers.Real):
            raise ValueError(f"{name} must be a real number, got {value!r}.")
        try:
            value = float(value)
        except (OverflowError, ValueError):
            raise ValueError(
                f"{name} must be finite, got {value!r}.",
            ) from None
        if not math.isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be positive and finite, got {value!r}.")
        if value > consts.MAX_QUALITY:
            raise ValueError(f"{name} must not exceed {consts.MAX_QUALITY}, got {value!r}.")
        return value

    # ==================== 2. PROBABILITY CALCULATIONS ====================

    @staticmethod
    def _calculate_tail_cutoff(quality: float) -> int:
        """Return the smallest goal count with a negligible upper tail.

        The Poisson mass above this count is below half of
        TAIL_PROBABILITY_TOLERANCE.
        """
        probability = math.exp(-quality)
        cumulative = probability
        goal = 0
        while 1.0 - cumulative >= consts.TAIL_PROBABILITY_TOLERANCE / 2:
            goal += 1
            probability *= quality / goal
            cumulative += probability
        return goal

    def _create_probability_table(self) -> list[list[float]]:
        """Build the home, away, and matching-score probability rows.

        Returns:
            Three rows of probabilities, each containing
            self._max_score + 1 elements in ascending goal-count order.
        """
        quality_a = self._quality_team_a
        quality_b = self._quality_team_b
        home = [math.exp(-quality_a)]
        away = [math.exp(-quality_b)]
        for goals in range(1, self._max_score + 1):
            home.append(home[-1] * quality_a / goals)
            away.append(away[-1] * quality_b / goals)
        draws = [
            home_probability * away_probability
            for home_probability, away_probability in zip(home, away)
        ]
        return [home, away, draws]

    def _calculate_outcome_probabilities(self) -> tuple[float, float, float]:
        """Return home-win, draw, and away-win probabilities."""
        home_row, away_row, draw_row = self._probability_table_goal_draws
        home = away = 0.0
        for winning in range(1, self._max_score + 1):
            for losing in range(winning):
                home += home_row[winning] * away_row[losing]
                away += home_row[losing] * away_row[winning]
        return home, sum(draw_row), away

    def _calculate_margin_distribution(self) -> dict[int, float]:
        """Return the goal-difference distribution (cached)."""
        if self._margin_probabilities is None:
            home_row, away_row, _ = self._probability_table_goal_draws
            margins: dict[int, float] = {}
            for home_goals, home_probability in enumerate(home_row):
                for away_goals, away_probability in enumerate(away_row):
                    margin = home_goals - away_goals
                    margins[margin] = (
                        margins.get(margin, 0.0)
                        + home_probability * away_probability
                    )
            self._margin_probabilities = margins
        return self._margin_probabilities

    def _calculate_total_distribution(self) -> dict[int, float]:
        """Return the total-goals distribution (cached)."""
        if self._total_probabilities is None:
            home_row, away_row, _ = self._probability_table_goal_draws
            totals: dict[int, float] = {}
            for home_goals, home_probability in enumerate(home_row):
                for away_goals, away_probability in enumerate(away_row):
                    total = home_goals + away_goals
                    totals[total] = (
                        totals.get(total, 0.0)
                        + home_probability * away_probability
                    )
            self._total_probabilities = totals
        return self._total_probabilities

    # ==================== 3. HANDICAPS ====================

    def calculate_handicap_odds_by_poisson(
        self,
    ) -> dict[float, BookmakerHandicap]:
        """Calculate fair handicap odds for the home and away teams.

        The line applies to the home team; the away team receives the
        opposite line.

        Returns:
            BookmakerHandicap objects keyed by line in ascending order.
            Lines where either side's odds fall below MIN_ODDS_TO_LINES, or
            where an outcome can never win, are omitted.
        """
        margins = self._calculate_margin_distribution()
        handicaps: list[BookmakerHandicap] = []
        for line_quarters in range(
            -4 * self._max_score, 4 * self._max_score + 1,
        ):
            line = line_quarters / 4
            home_odds = handicap_settlement(margins, line, HOME).fair_odds
            away_odds = handicap_settlement(margins, line, AWAY).fair_odds
            if home_odds is None or away_odds is None:
                continue
            handicaps.append(
                BookmakerHandicap(
                    line, round(home_odds, 3), round(away_odds, 3),
                ),
            )
        handicaps = BookmakerHandicap.get_only_meaningful_lines(handicaps)
        return {handicap.line: handicap for handicap in handicaps}

    # ==================== 4. TOTALS ====================

    def calculate_total_odds_by_poisson(self) -> dict[float, BookmakerTotal]:
        """Calculate fair over/under odds for total goals lines.

        Returns:
            BookmakerTotal objects keyed by line in ascending order. Lines
            where either side's odds fall below MIN_ODDS_TO_LINES, or where
            an outcome can never win, are omitted.
        """
        totals_distribution = self._calculate_total_distribution()
        totals: list[BookmakerTotal] = []
        for line_quarters in range(0, 8 * self._max_score + 1):
            line = line_quarters / 4
            over_odds = total_settlement(
                totals_distribution, line, OVER,
            ).fair_odds
            under_odds = total_settlement(
                totals_distribution, line, UNDER,
            ).fair_odds
            if over_odds is None or under_odds is None:
                continue
            totals.append(
                BookmakerTotal(
                    line, round(over_odds, 3), round(under_odds, 3),
                ),
            )
        totals = BookmakerTotal.get_only_meaningful_lines(totals)
        return {total.line: total for total in totals}

    # ==================== 5. SETTLEMENT PROBABILITIES ====================

    def calculate_handicap_settlement_probabilities(
        self, line: float, selection: str,
    ) -> SettlementProbabilities:
        """Return settlement outcome probabilities for a handicap bet.

        Args:
            line: Handicap line applied to the home team; the away team
                receives the opposite line.
            selection: "home" or "away".

        Returns:
            The probabilities of full win, half win, push, half loss, and
            full loss of one unit staked on the line; they sum to 1.

        Raises:
            ValueError: If the line is not a multiple of 0.25 or the
                selection is unknown.
        """
        return handicap_settlement(
            self._calculate_margin_distribution(), line, selection,
        )

    def calculate_total_settlement_probabilities(
        self, line: float, selection: str,
    ) -> SettlementProbabilities:
        """Return settlement outcome probabilities for a total goals bet.

        Args:
            line: Total goals line.
            selection: "over" or "under".

        Returns:
            The probabilities of full win, half win, push, half loss, and
            full loss of one unit staked on the line; they sum to 1.

        Raises:
            ValueError: If the line is not a multiple of 0.25 or the
                selection is unknown.
        """
        return total_settlement(
            self._calculate_total_distribution(), line, selection,
        )

    # ==================== 6. UTILITIES ====================

    @staticmethod
    def _to_odds(probability: float) -> float:
        """Convert a probability to fair decimal odds rounded to 3 places.

        Raises:
            ValueError: If the probability is zero.
        """
        if probability <= 0.0:
            raise ValueError("Outcome probability underflowed to zero; odds are undefined.")
        return round(1 / probability, 3)

    @staticmethod
    def get_opposite_odds(odds: float) -> float:
        """Return the fair odds of the outcome complementary to a probability.

        Args:
            odds: Probability of the original outcome, despite the name.

        Returns:
            Decimal odds with zero expected profit, rounded to three
            decimal places.

        Raises:
            ValueError: If the value is not a probability between 0 and 1,
                or the complementary outcome is impossible.
        """
        if not isinstance(odds, numbers.Real):
            raise ValueError(f"Probability must be a real number, got {odds!r}.")
        try:
            odds = float(odds)
        except (OverflowError, ValueError):
            raise ValueError(
                "Probability must be a finite number between 0 and 1.",
            ) from None
        if not math.isfinite(odds) or not 0 <= odds <= 1:
            raise ValueError("Probability must be a finite number between 0 and 1, got {odds!r}.")
        complement = 1.0 - odds
        if complement <= 0.0:
            raise ValueError(f"The complementary outcome is impossible for {odds!r}.")
        return round(1 / complement, 3)

    def print_probability_table_goal_draws(self) -> None:
        """Print home, away, and matching-score probabilities as a grid."""
        goals = range(self._max_score + 1)
        rows = self.probability_table_goal_draws
        table: list[list[str]] = [
            [" ", *(str(goal) for goal in goals)],
            ["Home to score", *(f"{p:.2%}" for p in rows[0])],
            ["Away to score", *(f"{p:.2%}" for p in rows[1])],
            ["Draw cor. score", *(f"{p:.2%}" for p in rows[2])],
        ]
        print(tabulate(table, headers="firstrow", tablefmt="grid"))
