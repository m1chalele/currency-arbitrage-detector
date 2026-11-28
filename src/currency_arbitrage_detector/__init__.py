"""Fee-adjusted currency arbitrage detection."""

from currency_arbitrage_detector.detector import (
    ArbitrageOpportunity,
    find_arbitrage_opportunities,
)
from currency_arbitrage_detector.models import Quote

__all__ = ["ArbitrageOpportunity", "Quote", "find_arbitrage_opportunities"]
