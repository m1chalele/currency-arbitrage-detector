import argparse
from decimal import Decimal, InvalidOperation

from currency_arbitrage_detector.detector import (
    ArbitrageOpportunity,
    find_arbitrage_opportunities,
)
from currency_arbitrage_detector.rates import RateProviderError, fetch_quotes


def _decimal_argument(value: str) -> Decimal:
    """Parse a finite decimal value and report invalid input through argparse."""
    try:
        result = Decimal(value)
    except InvalidOperation as exc:
        raise argparse.ArgumentTypeError("must be a number") from exc
    if not result.is_finite():
        raise argparse.ArgumentTypeError("must be finite")
    return result


def _format_opportunity(opportunity: ArbitrageOpportunity) -> str:
    """Turn one cycle into a compact, human-readable summary."""
    cycle = " -> ".join(opportunity.cycle)
    return (
        f"{cycle} | {opportunity.trade_count} trades | "
        f"final {opportunity.final_amount:.6f} {opportunity.cycle[0]} | "
        f"profit {opportunity.profit:.6f} "
        f"({opportunity.return_percent:.4f}%)"
    )


def main() -> None:
    """Parse options, fetch rates, find cycles, and print the results."""
    parser = argparse.ArgumentParser(
        description="Find fee-adjusted currency arbitrage cycles using live reference rates."
    )
    parser.add_argument("--base", required=True, help="Starting currency (for example USD)")
    parser.add_argument("--amount", required=True, type=_decimal_argument, help="Starting amount")
    parser.add_argument(
        "--fee-percent",
        required=True,
        type=_decimal_argument,
        help="Fee charged on each conversion, as a percentage",
    )
    parser.add_argument(
        "--currencies",
        default="USD,EUR,GBP,JPY",
        help="Comma-separated currencies to compare (default: USD,EUR,GBP,JPY)",
    )
    parser.add_argument(
        "--max-trades",
        type=int,
        default=4,
        help="Maximum conversions in a cycle (default: 4)",
    )
    args = parser.parse_args()
    currencies = [currency.strip().upper() for currency in args.currencies.split(",")]
    if args.base.upper() not in currencies:
        parser.error("--base must be included in --currencies")

    try:
        quotes = fetch_quotes(currencies)
        opportunities = find_arbitrage_opportunities(
            quotes=quotes,
            starting_currency=args.base,
            starting_amount=args.amount,
            fee_percent=args.fee_percent,
            max_trades=args.max_trades,
        )
    except (RateProviderError, ValueError) as exc:
        parser.error(str(exc))

    dates = sorted({quote.date for quote in quotes})
    print(f"Rate source: Frankfurter reference rates (date(s): {', '.join(dates)})")
    print("Rates are indicative and do not account for spreads, slippage, or transfer costs.")
    if not opportunities:
        print("No profitable cycles found for these rates and fee.")
        return

    # The detector sorts by trade count, so its first result is the shortest cycle.
    shortest = opportunities[0]
    # All candidates use the same starting amount, so greatest profit is greatest return.
    most_profitable = max(
        opportunities,
        key=lambda opportunity: (
            opportunity.profit,
            -opportunity.trade_count,
            opportunity.cycle,
        ),
    )
    print(f"\nFewest-trade profitable cycle: {_format_opportunity(shortest)}")
    if most_profitable.cycle != shortest.cycle:
        print(f"Highest-return cycle: {_format_opportunity(most_profitable)}")


if __name__ == "__main__":
    main()
