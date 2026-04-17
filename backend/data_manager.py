# SOLE data-fetching module: the ONLY file permitted to call yfinance; builds and stores the snapshot

from __future__ import annotations

from datetime import datetime

import yfinance as yf

from snapshot import Snapshot, set_snapshot

# ---------------------------------------------------------------------------
# Asset currency metadata (native trading currency, before FX conversion)
# FX conversion logic lives in fx_handler.py — do NOT apply it here.
# ---------------------------------------------------------------------------

ASSET_CURRENCY: dict[str, str] = {
    # --- Equities US ---
    "SPY":     "USD",   # S&P 500
    "QQQ":     "USD",   # Nasdaq 100
    "IWM":     "USD",   # Russell 2000

    # --- Equities Europe ---
    "EXW1.DE": "EUR",   # MSCI World (EUR-listed)
    "MEUD.PA": "EUR",   # MSCI Europe

    # --- Equities EM & Asia ---
    "EEM":     "USD",   # MSCI Emerging Markets
    "EWJ":     "USD",   # MSCI Japan
    "FXI":     "USD",   # China large caps

    # --- Fixed Income ---
    "AGG":     "USD",   # US Bonds aggregate
    "IEAC.L":  "GBP",   # Corporate bonds EUR
    "AGGG.L":  "GBP",   # Global aggregate (EUR-hedged)

    # --- Commodities & Alternatives ---
    "GLD":     "USD",   # Gold
    "USO":     "USD",   # Oil (WTI)
    "BTC-USD": "USD",   # Bitcoin

    # --- Benchmarks ---
    "ACWI":    "USD",   # MSCI All Country World
}

ASSET_METADATA: dict[str, dict] = {
    "SPY":     {"name": "S&P 500",                  "category": "Equities US"},
    "QQQ":     {"name": "Nasdaq 100",               "category": "Equities US"},
    "IWM":     {"name": "Russell 2000",             "category": "Equities US"},
    "EXW1.DE": {"name": "MSCI World (EUR)",         "category": "Equities Europe"},
    "MEUD.PA": {"name": "MSCI Europe",              "category": "Equities Europe"},
    "EEM":     {"name": "MSCI Emerging Markets",    "category": "Equities EM & Asia"},
    "EWJ":     {"name": "MSCI Japan",               "category": "Equities EM & Asia"},
    "FXI":     {"name": "China Large Caps",         "category": "Equities EM & Asia"},
    "AGG":     {"name": "US Bonds Aggregate",       "category": "Fixed Income"},
    "IEAC.L":  {"name": "Corporate Bonds EUR",      "category": "Fixed Income"},
    "AGGG.L":  {"name": "Global Aggregate (EUR-h)", "category": "Fixed Income"},
    "GLD":     {"name": "Gold",                     "category": "Commodities"},
    "USO":     {"name": "Oil (WTI)",                "category": "Commodities"},
    "BTC-USD": {"name": "Bitcoin",                  "category": "Alternatives"},
    "ACWI":    {"name": "MSCI All Country World",   "category": "Benchmarks"},
}

# Benchmark tickers are always fetched alongside user-requested assets.
# They are stored in snapshot.benchmark_prices, NOT in snapshot.tickers.
BENCHMARK_TICKERS: list[str] = ["ACWI", "SPY"]

_FX_TICKER_EURUSD = "EURUSD=X"
_FX_TICKER_EURGBP = "EURGBP=X"
_FX_TICKERS = [_FX_TICKER_EURUSD, _FX_TICKER_EURGBP]
_MIN_TRADING_DAYS = 20


def refresh(
    tickers: list[str],
    start_date: str,
    end_date: str,
) -> Snapshot:
    """
    Fetch Adj Close prices for all requested tickers, benchmark tickers, and FX pairs.

    This is the ONLY function in the entire project permitted to call yfinance.
    Prices are stored raw in their native currency — no FX conversion is applied here.
    Benchmark tickers are always appended to the download call and stored separately.

    Parameters
    ----------
    tickers    : asset tickers to include in the portfolio (user-requested)
    start_date : inclusive start date, ISO format YYYY-MM-DD
    end_date   : inclusive end date,   ISO format YYYY-MM-DD

    Returns
    -------
    Snapshot stored in memory via set_snapshot() and returned to the caller.

    Raises
    ------
    ValueError  if any ticker returns entirely NaN data.
    """
    all_tickers = tickers + BENCHMARK_TICKERS + _FX_TICKERS

    # ------------------------------------------------------------------
    # Single yfinance call for all tickers + benchmarks + FX.
    # auto_adjust=True → yfinance returns adjusted prices under "Close".
    # ------------------------------------------------------------------
    raw = yf.download(
        tickers=all_tickers,
        start=start_date,
        end=end_date,
        auto_adjust=True,
        progress=False,
        threads=True,
    )

    if isinstance(raw.columns, type(None)) or raw.empty:
        raise ValueError(
            f"yfinance returned no data for the requested tickers and date range "
            f"({start_date} → {end_date})."
        )

    close = raw["Close"] if "Close" in raw.columns.get_level_values(0) else raw

    warnings: list[str] = []

    # ------------------------------------------------------------------
    # Helper: validate and extract a single series from close DataFrame
    # ------------------------------------------------------------------
    def _extract(ticker: str, allow_short: bool = False) -> object:
        if ticker not in close.columns:
            raise ValueError(
                f"No data returned for ticker: {ticker}. "
                "Check the symbol or date range."
            )
        series = close[ticker].dropna()
        if series.empty:
            raise ValueError(
                f"No data returned for ticker: {ticker}. "
                "Check the symbol or date range."
            )
        if not allow_short and len(series) < _MIN_TRADING_DAYS:
            warnings.append(
                f"Warning: {ticker} has only {len(series)} days of data. "
                "Results may be unreliable."
            )
        return series

    # ------------------------------------------------------------------
    # Validate and extract user asset tickers
    # ------------------------------------------------------------------
    prices: dict[str, object] = {}
    for ticker in tickers:
        prices[ticker] = _extract(ticker)

    # ------------------------------------------------------------------
    # Validate and extract benchmark tickers (stored separately)
    # ------------------------------------------------------------------
    benchmark_prices: dict[str, object] = {}
    for ticker in BENCHMARK_TICKERS:
        benchmark_prices[ticker] = _extract(ticker, allow_short=True)

    # ------------------------------------------------------------------
    # Validate and extract FX series
    # ------------------------------------------------------------------
    eurusd_series = _extract(_FX_TICKER_EURUSD, allow_short=True)
    eurgbp_series = _extract(_FX_TICKER_EURGBP, allow_short=True)

    # ------------------------------------------------------------------
    # Build and store the snapshot
    # ------------------------------------------------------------------
    snapshot = Snapshot(
        tickers=tickers,
        fx_tickers=_FX_TICKERS,
        start_date=start_date,
        end_date=end_date,
        prices=prices,
        eurusd=eurusd_series,
        eurgbp=eurgbp_series,
        benchmark_prices=benchmark_prices,
        fetched_at=datetime.utcnow(),
        warnings=warnings,
    )

    set_snapshot(snapshot)
    return snapshot
