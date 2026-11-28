import unittest
from decimal import Decimal

from currency_arbitrage_detector.detector import find_arbitrage_opportunities
from currency_arbitrage_detector.models import Quote


class FindArbitrageOpportunitiesTests(unittest.TestCase):
    def setUp(self) -> None:
        self.quotes = [
            Quote("USD", "EUR", Decimal("0.9"), "2026-01-01"),
            Quote("EUR", "USD", Decimal("1.12"), "2026-01-01"),
            Quote("USD", "GBP", Decimal("0.8"), "2026-01-01"),
            Quote("GBP", "USD", Decimal("1.3"), "2026-01-01"),
            Quote("EUR", "GBP", Decimal("1.2"), "2026-01-01"),
            Quote("GBP", "EUR", Decimal("0.85"), "2026-01-01"),
        ]

    def test_returns_profitable_cycles_with_fees_applied_per_trade(self) -> None:
        opportunities = find_arbitrage_opportunities(
            self.quotes,
            "USD",
            Decimal("100"),
            Decimal("0.5"),
        )

        self.assertTrue(opportunities)
        two_trade = next(item for item in opportunities if item.cycle == ("USD", "GBP", "USD"))
        self.assertEqual(two_trade.final_amount, Decimal("100") * Decimal("0.8") * Decimal("1.3") * Decimal("0.995") ** 2)

    def test_fee_can_remove_an_apparent_opportunity(self) -> None:
        small_edge_quotes = [
            Quote("USD", "EUR", Decimal("0.9"), "2026-01-01"),
            Quote("EUR", "USD", Decimal("1.12"), "2026-01-01"),
        ]
        opportunities = find_arbitrage_opportunities(
            small_edge_quotes,
            "USD",
            Decimal("100"),
            Decimal("2"),
        )

        self.assertFalse(opportunities)

    def test_reports_fewest_trade_cycle_before_longer_cycles(self) -> None:
        opportunities = find_arbitrage_opportunities(
            self.quotes,
            "USD",
            Decimal("100"),
            Decimal("0"),
            max_trades=3,
        )

        self.assertEqual(opportunities[0].trade_count, 2)
        self.assertTrue(all(item.trade_count <= 3 for item in opportunities))

    def test_rejects_invalid_fee_and_starting_amount(self) -> None:
        with self.assertRaises(ValueError):
            find_arbitrage_opportunities(
                self.quotes, "USD", Decimal("100"), Decimal("100")
            )
        with self.assertRaises(ValueError):
            find_arbitrage_opportunities(
                self.quotes, "USD", Decimal("0"), Decimal("0")
            )

    def test_rejects_duplicate_pair_quotes(self) -> None:
        with self.assertRaisesRegex(ValueError, "Duplicate quote"):
            find_arbitrage_opportunities(
                self.quotes + [self.quotes[0]],
                "USD",
                Decimal("100"),
                Decimal("0"),
            )


if __name__ == "__main__":
    unittest.main()
