import math
import numbers


class Probability:
    """Represents a probability with percentage formatting and arithmetic.

    Attributes:
        _probability: Probability value represented as a float.
    """

    def __init__(self, probability: float) -> None:
        """Initialize the probability as an unrounded float.

        Args:
            probability: Probability value between 0 and 1.

        Raises:
            ValueError: If the value is not a finite number in [0, 1].
        """
        self._probability = self._validate_probability(probability)

    @property
    def probability(self) -> float:
        """Return the probability value."""
        return self._probability

    @probability.setter
    def probability(self, value: float) -> None:
        """Set the probability within the valid range.

        Args:
            value: New probability value.

        Raises:
            ValueError: If the value is not a finite number in [0, 1].
        """
        self._probability = self._validate_probability(value)

    @staticmethod
    def _validate_probability(probability: float) -> float:
        """Return the probability as a float in the range [0, 1].

        Raises:
            ValueError: If the value is not a finite number in [0, 1].
        """
        if not isinstance(probability, numbers.Real):
            raise ValueError(f"Probability must be a real number, got {probability!r}.")
        try:
            probability = float(probability)
        except (OverflowError, ValueError):
            raise ValueError(
                "Probability must be a finite number between 0 and 1.",
            ) from None
        if not math.isfinite(probability) or not 0 <= probability <= 1:
            raise ValueError("Probability must be a finite number between 0 and 1, got {probability!r}.")
        return probability

    def __str__(self) -> str:
        """Return the probability formatted as a percentage."""
        return f"{self._probability:.2%}"

    def __repr__(self) -> str:
        """Return the probability formatted as a percentage."""
        return f"{self._probability:.2%}"

    def __mul__(self, other: "Probability") -> float:
        """Multiply two probabilities."""
        return self._probability * other._probability

    def __add__(self, other: "float | Probability") -> float:
        """Add a number or another probability to the probability."""
        return self._probability + other

    def __sub__(self, other: float) -> float:
        """Subtract a number from the probability."""
        return self._probability - other

    def __radd__(self, other: float) -> float:
        """Support addition with a number on the left."""
        return self._probability + other
