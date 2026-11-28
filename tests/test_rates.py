import json
import unittest
from decimal import Decimal
from io import BytesIO
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from currency_arbitrage_detector.rates import RateProviderError, fetch_quotes


class FetchQuotesTests(unittest.TestCase):
    def test_fetches_directed_quotes_for_each_requested_base(self) -> None:
        def fake_urlopen(request, timeout):
            query = parse_qs(urlparse(request.full_url).query)
            base = query["base"][0]
            rates = {
                "USD": {"EUR": "0.9", "GBP": "0.8"},
                "EUR": {"USD": "1.1", "GBP": "0.88"},
                "GBP": {"USD": "1.25", "EUR": "1.1"},
            }
            rows = [
                {
                    "date": "2026-01-01",
                    "base": base,
                    "quote": quote,
                    "rate": rate,
                }
                for quote, rate in rates[base].items()
            ]
            rows.append(
                {
                    "date": "2026-01-01",
                    "base": base,
                    "quote": base,
                    "rate": 1,
                }
            )
            return BytesIO(json.dumps(rows).encode("utf-8"))

        with patch("currency_arbitrage_detector.rates.urlopen", side_effect=fake_urlopen):
            quotes = fetch_quotes(["usd", "eur", "gbp"])

        self.assertEqual(len(quotes), 6)
        self.assertEqual(quotes[0].rate, Decimal("0.9"))

    def test_raises_when_provider_omits_a_requested_pair(self) -> None:
        response = BytesIO(
            json.dumps(
                [{"date": "2026-01-01", "base": "USD", "quote": "EUR", "rate": 0.9}]
            ).encode("utf-8")
        )
        with patch("currency_arbitrage_detector.rates.urlopen", return_value=response):
            with self.assertRaisesRegex(RateProviderError, "omitted requested pairs"):
                fetch_quotes(["USD", "EUR", "GBP"])


if __name__ == "__main__":
    unittest.main()
