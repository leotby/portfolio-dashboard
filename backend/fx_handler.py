# FX conversion module: converts native-currency prices to EUR using EURUSD=X and EURGBP=X time series

from __future__ import annotations

import pandas as pd

from data_manager import ASSET_CURRENCY
from snapshot import Snapshot, get_snapshot

_MIN_ALIGNED_DAYS = 20


def get_asset_currency(ticker: str) -> str:
    """
    Return the native trading currency for a given ticker.

    Raises
    ------
    ValueError  if the ticker is not registered in ASSET_CURRENCY.
    """
    if ticker not in ASSET_CURRENCY:
        raise ValueError(
            f"Unknown ticker: {ticker}. "
            "Add it to ASSET_CURRENCY in data_manager.py"
        )
    return ASSET_CURRENCY[ticker]


def convert_to_eur(
    prices: pd.Series,
    currency: str,
    eurusd: pd.Series,
    eurgbp: pd.Series,
) -> pd.Series:
    """
    Convert a native-currency price series to EUR.

    Alignment rule (master rule for this project):
    - Inner join on date index: only dates present in BOTH the price series
      and the relevant FX series are kept.
    - No forward-fill, no interpolation, no weekend extrapolation.

    Parameters
    ----------
    prices   : raw price series in the asset's native currency
    currency : "USD", "GBP", or "EUR"
    eurusd   : EURUSD=X daily close series from the snapshot
    eurgbp   : EURGBP=X daily close series from the snapshot

    Returns
    -------
    pd.Series of prices expressed in EUR, aligned date index.

    Raises
    ------
    ValueError  for unsupported currencies or insufficient aligned data.
    """
    if currency == "EUR":
        return prices

    if currency == "USD":
        aligned_prices, aligned_fx = prices.align(eurusd, join="inner")
    elif currency == "GBP":
        aligned_prices, aligned_fx = prices.align(eurgbp, join="inner")
    else:
        raise ValueError(f"Unsupported currency: {currency}")

    if len(aligned_prices) < _MIN_ALIGNED_DAYS:
        raise ValueError(
            f"Insufficient overlapping data between prices and FX series after alignment. "
            f"Got {len(aligned_prices)} days, need at least {_MIN_ALIGNED_DAYS}."
        )

    return aligned_prices / aligned_fx


def build_eur_price_series(snapshot: Snapshot | None = None) -> dict[str, pd.Series]:
    """
    Convert all tickers in the snapshot from their native currency to EUR.

    This is the entry point that portfolio_engine.py calls in Layer 3.
    If no snapshot is passed explicitly, the in-memory snapshot is used.

    Parameters
    ----------
    snapshot : optional Snapshot; if None, get_snapshot() is called.

    Returns
    -------
    dict mapping each ticker to its EUR-denominated price series.
    """
    if snapshot is None:
        snapshot = get_snapshot()

    eur_prices: dict[str, pd.Series] = {}

    for ticker in snapshot.tickers:
        currency = get_asset_currency(ticker)
        eur_series = convert_to_eur(
            prices=snapshot.prices[ticker],
            currency=currency,
            eurusd=snapshot.eurusd,
            eurgbp=snapshot.eurgbp,
        )
        eur_prices[ticker] = eur_series

    return eur_prices
