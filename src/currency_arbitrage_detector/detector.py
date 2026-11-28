from dataclasses import dataclass
from decimal import Decimal

from currency_arbitrage_detector.models import Quote


@dataclass(frozen=True)
class ArbitrageOpportunity:
    """A conversion cycle and the amount it returns to its starting currency."""

    cycle: tuple[str, ...]
    trade_count: int
    initial_amount: Decimal
    final_amount: Decimal

    @property
    def profit(self) -> Decimal:
        """Return the amount gained after completing the cycle."""
        return self.final_amount - self.initial_amount

    @property
    def return_percent(self) -> Decimal:
        """Return the profit as a percentage of the starting amount."""
        return self.profit / self.initial_amount * Decimal("100")


def find_arbitrage_opportunities(
    quotes: list[Quote],
    starting_currency: str,
    starting_amount: Decimal,
    fee_percent: Decimal,
    max_trades: int = 4,
) -> list[ArbitrageOpportunity]:
    """Find profitable simple cycles that start and end in one currency.

    Quotes are directed: a quote from USD to EUR does not imply the reverse
    rate. The search applies the fee to every conversion and stops at
    ``max_trades`` so the number of paths checked stays bounded.
    """
    starting_currency = starting_currency.upper()
    if not starting_currency.isalpha() or len(starting_currency) != 3:
        raise ValueError(f"Invalid starting currency: {starting_currency}")
    if not starting_amount.is_finite() or starting_amount <= 0:
        raise ValueError("Starting amount must be finite and greater than zero")
    if not fee_percent.is_finite() or fee_percent < 0 or fee_percent >= 100:
        raise ValueError("Fee percentage must be at least 0 and less than 100")
    if max_trades < 2:
        raise ValueError("Maximum trades must be at least 2")

    # Store only outgoing quotes for each currency to make each search step direct.
    adjacency: dict[str, list[Quote]] = {}
    # A single rate per directed pair is expected; duplicates would make a path ambiguous.
    seen_pairs: set[tuple[str, str]] = set()
    currencies: set[str] = set()
    for quote in quotes:
        pair = (quote.base, quote.quote)
        if pair in seen_pairs:
            raise ValueError(f"Duplicate quote for {quote.base}/{quote.quote}")
        seen_pairs.add(pair)
        currencies.update(pair)
        adjacency.setdefault(quote.base, []).append(quote)

    if starting_currency not in currencies:
        raise ValueError(f"No rates found for starting currency {starting_currency}")

    # Convert a percentage fee into the fraction of each conversion that remains.
    fee_multiplier = (Decimal("100") - fee_percent) / Decimal("100")
    opportunities: list[ArbitrageOpportunity] = []

    def visit(
        currency: str,
        path: list[str],
        product: Decimal,
    ) -> None:
        """Explore outgoing conversions while carrying the current net rate."""
        for quote in adjacency.get(currency, []):
            next_currency = quote.quote
            # Multiply by both the quoted exchange rate and the amount retained after fees.
            next_product = product * quote.rate * fee_multiplier

            if next_currency == starting_currency:
                # The path has one entry per prior conversion; this edge closes the cycle.
                trade_count = len(path)
                # A product above 1 means the round trip returns more than it started with.
                if 2 <= trade_count <= max_trades and next_product > 1:
                    opportunities.append(
                        ArbitrageOpportunity(
                            cycle=tuple(path + [starting_currency]),
                            trade_count=trade_count,
                            initial_amount=starting_amount,
                            final_amount=starting_amount * next_product,
                        )
                    )
            # Avoid revisiting intermediate currencies: only simple cycles are needed here.
            elif next_currency not in path and len(path) < max_trades:
                visit(next_currency, path + [next_currency], next_product)

    visit(starting_currency, [starting_currency], Decimal("1"))
    # Prefer fewer conversions, then greater profit, then a stable alphabetical order.
    return sorted(
        opportunities,
        key=lambda opportunity: (
            opportunity.trade_count,
            -opportunity.profit,
            opportunity.cycle,
        ),
    )
