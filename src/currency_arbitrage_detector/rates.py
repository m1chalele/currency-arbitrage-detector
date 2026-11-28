import json
from decimal import Decimal, InvalidOperation
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from currency_arbitrage_detector.models import Quote

DEFAULT_API_URL = "https://api.frankfurter.dev/v2/rates"


class RateProviderError(Exception):
    """Raised when live exchange rates cannot be retrieved or validated."""


def fetch_quotes(
    currencies: list[str],
    timeout: float = 10,
    api_url: str = DEFAULT_API_URL,
) -> list[Quote]:
    """Fetch every directed pair among the selected currencies.

    Each currency is requested as a base because the rate from A to B can differ
    from the rate from B to A. Missing pairs are errors rather than silently
    being treated as unavailable conversions.
    """
    normalized = [currency.upper() for currency in currencies]
    if len(normalized) < 2:
        raise ValueError("At least two currencies are required")
    if len(set(normalized)) != len(normalized):
        raise ValueError("Currency list must not contain duplicates")
    for currency in normalized:
        if len(currency) != 3 or not currency.isalpha():
            raise ValueError(f"Invalid currency code: {currency}")

    quotes: list[Quote] = []
    targets = [currency for currency in normalized]
    for base in normalized:
        # Ask the provider for this base against all selected quote currencies.
        query = urlencode({"base": base, "quotes": ",".join(targets)})
        request = Request(
            f"{api_url}?{query}",
            headers={"Accept": "application/json", "User-Agent": "currency-arbitrage-detector/0.1"},
        )
        try:
            with urlopen(request, timeout=timeout) as response:
                rows = json.loads(response.read().decode("utf-8"))
        except (URLError, TimeoutError, OSError) as exc:
            raise RateProviderError(f"Could not fetch rates for {base}: {exc}") from exc
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise RateProviderError(f"Invalid JSON response for {base}: {exc}") from exc

        if not isinstance(rows, list):
            raise RateProviderError(f"Unexpected rate response for {base}: expected a list")

        returned: set[str] = set()
        for row in rows:
            if not isinstance(row, dict):
                raise RateProviderError(f"Unexpected rate entry for {base}")
            try:
                quote_currency = str(row["quote"]).upper()
                row_base = str(row["base"]).upper()
                # Some APIs include a 1:1 base-to-itself row; it is not a trade.
                if row_base != base or quote_currency not in targets or quote_currency == base:
                    continue
                rate = Decimal(str(row["rate"]))
                date = str(row["date"])
                quote = Quote(row_base, quote_currency, rate, date)
            except (KeyError, InvalidOperation, ValueError) as exc:
                raise RateProviderError(f"Invalid rate entry for {base}: {exc}") from exc
            if quote_currency in returned:
                raise RateProviderError(f"Duplicate rate for {base}/{quote_currency}")
            returned.add(quote_currency)
            quotes.append(quote)

        # Require a complete directed graph for the requested currency set.
        missing = set(targets) - {base} - returned
        if missing:
            missing_pairs = ", ".join(f"{base}/{target}" for target in sorted(missing))
            raise RateProviderError(f"Rate provider omitted requested pairs: {missing_pairs}")

    return quotes
