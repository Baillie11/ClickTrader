"""Market data service for ASX via IB."""
from typing import Optional
from brokers.ib_trader import IBTrader


def get_realtime_price(ib: IBTrader, symbol: str) -> Optional[float]:
    """Get real-time (or latest) price for an ASX symbol via IB.

    Args:
        ib: Connected IBTrader instance
        symbol: ASX stock symbol (e.g., 'BHP')
    Returns:
        float or None
    """
    if not ib or not ib.is_connected():
        return None
    return ib.get_quote(symbol)
