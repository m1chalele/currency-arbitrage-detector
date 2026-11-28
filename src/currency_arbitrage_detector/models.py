from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Quote:
    """One directed rate: base amount × rate = equivalent quote amount."""

    base: str
    quote: str
    rate: Decimal
    date: str

    def __post_init__(self) -> None:
        """Normalize currency codes and reject unusable exchange rates."""
        base = self.base.upper()
        quote = self.quote.upper()
        if len(base) != 3 or not base.isalpha():
            raise ValueError(f"Invalid base currency: {self.base}")
        if len(quote) != 3 or not quote.isalpha():
            raise ValueError(f"Invalid quote currency: {self.quote}")
        if base == quote:
            raise ValueError("A quote must be between two different currencies")
        if not self.rate.is_finite() or self.rate <= 0:
            raise ValueError("Exchange rates must be finite and greater than zero")
        if not self.date:
            raise ValueError("Quote date must not be empty")
        object.__setattr__(self, "base", base)
        object.__setattr__(self, "quote", quote)
