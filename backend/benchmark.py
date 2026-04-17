# Benchmark construction: builds the reference portfolio using the same engine and FX pipeline as the user portfolio

from __future__ import annotations

from data_manager import ASSET_METADATA
from fx_handler import convert_to_eur, get_asset_currency
from snapshot import get_snapshot


def compute_benchmark(ticker: str) -> dict:
    """
    Compute cumulative performance for a benchmark ticker, expressed in EUR (base 100).

    Uses the same FX conversion pipeline as portfolio_engine — no special treatment.
    Benchmark prices are read from snapshot.benchmark_prices (never from snapshot.prices).

    Parameters
    ----------
    ticker : benchmark ticker, must be present in snapshot.benchmark_prices

    Returns
    -------
    dict with keys: ticker, name, dates, values

    Raises
    ------
    RuntimeError  if no snapshot is loaded.
    ValueError    if ticker is not found in snapshot.benchmark_prices.
    """
    snapshot = get_snapshot()

    if ticker not in snapshot.benchmark_prices:
        raise ValueError(
            f"Benchmark ticker {ticker} not found in snapshot. "
            "Include it in the refresh call."
        )

    # ------------------------------------------------------------------
    # FX conversion: raw prices → EUR (same pipeline as portfolio_engine)
    # ------------------------------------------------------------------
    currency = get_asset_currency(ticker)
    raw_prices = snapshot.benchmark_prices[ticker]

    eur_prices = convert_to_eur(
        prices=raw_prices,
        currency=currency,
        eurusd=snapshot.eurusd,
        eurgbp=snapshot.eurgbp,
    )

    # ------------------------------------------------------------------
    # Cumulative performance normalized to 100
    # ------------------------------------------------------------------
    returns = eur_prices.pct_change().dropna()
    cumulative = (1 + returns).cumprod()
    cumulative = cumulative / cumulative.iloc[0] * 100

    return {
        "ticker": ticker,
        "name": ASSET_METADATA[ticker]["name"],
        "dates":  [d.strftime("%Y-%m-%d") for d in cumulative.index],
        "values": [round(v, 6) for v in cumulative.tolist()],
    }
