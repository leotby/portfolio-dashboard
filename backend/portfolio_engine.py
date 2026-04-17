# Portfolio computation engine: reads exclusively from the in-memory snapshot, NEVER fetches data

from __future__ import annotations

from math import sqrt

import pandas as pd

from fx_handler import build_eur_price_series
from snapshot import get_snapshot

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _align_prices(eur_prices: dict[str, pd.Series], tickers: list[str]) -> pd.DataFrame:
    """
    Inner-join all EUR price series onto a common date index.
    Only dates present in every series are kept — no forward-fill.
    """
    df = pd.concat(
        {ticker: eur_prices[ticker] for ticker in tickers},
        axis=1,
        join="inner",
    )
    df.columns = tickers
    return df


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def compute_portfolio_returns(weights: dict[str, float]) -> pd.Series:
    """
    Compute daily simple portfolio returns in EUR for the given weight allocation.

    Parameters
    ----------
    weights : dict mapping ticker → weight (must sum to 1.0, all non-negative)

    Returns
    -------
    pd.Series of daily portfolio returns, date-indexed.

    Raises
    ------
    RuntimeError  if no snapshot is loaded.
    ValueError    if weights are invalid (unknown ticker, negative, or don't sum to 1).
    """
    snapshot = get_snapshot()
    eur_prices = build_eur_price_series(snapshot)

    # ------------------------------------------------------------------
    # Validate weights
    # ------------------------------------------------------------------
    for ticker in weights:
        if ticker not in snapshot.tickers:
            raise ValueError(f"Ticker {ticker} not found in snapshot.")

    for ticker, w in weights.items():
        if w < 0:
            raise ValueError(
                f"Negative weight for {ticker}. Only long positions allowed."
            )

    weight_sum = sum(weights.values())
    if abs(weight_sum - 1.0) >= 1e-6:
        raise ValueError(f"Weights must sum to 1.0. Got {weight_sum}.")

    # ------------------------------------------------------------------
    # Align all price series to a common date index (inner join)
    # ------------------------------------------------------------------
    tickers = list(weights.keys())
    prices_df = _align_prices(eur_prices, tickers)

    # ------------------------------------------------------------------
    # Daily simple returns
    # ------------------------------------------------------------------
    returns_df = prices_df.pct_change().dropna()

    # ------------------------------------------------------------------
    # Weighted portfolio return series
    # ------------------------------------------------------------------
    portfolio_returns = sum(
        weights[ticker] * returns_df[ticker] for ticker in tickers
    )

    return portfolio_returns


def compute_cumulative_performance(weights: dict[str, float]) -> pd.Series:
    """
    Compute cumulative portfolio performance normalized to 100 at inception.

    Parameters
    ----------
    weights : dict mapping ticker → weight

    Returns
    -------
    pd.Series of cumulative performance starting at 100, date-indexed.
    """
    portfolio_returns = compute_portfolio_returns(weights)

    cumulative = (1 + portfolio_returns).cumprod()
    cumulative = cumulative / cumulative.iloc[0] * 100

    return cumulative


def compute_metrics(weights: dict[str, float]) -> dict:
    """
    Compute summary performance metrics for the given weight allocation.

    Metrics are computed from daily simple returns and expressed as decimals
    (e.g. 0.12 = 12% return). Annualisation uses 252 trading days.
    Risk-free rate is zero for the Sharpe ratio.

    Parameters
    ----------
    weights : dict mapping ticker → weight

    Returns
    -------
    dict with keys:
        total_return, annualized_return, annualized_volatility,
        sharpe_ratio, max_drawdown
    """
    portfolio_returns = compute_portfolio_returns(weights)
    cumulative = (1 + portfolio_returns).cumprod()
    cumulative = cumulative / cumulative.iloc[0] * 100

    n_days = len(portfolio_returns)

    total_return = (cumulative.iloc[-1] / 100) - 1
    annualized_return = (1 + total_return) ** (252 / n_days) - 1
    annualized_volatility = portfolio_returns.std() * sqrt(252)
    sharpe_ratio = (
        annualized_return / annualized_volatility
        if annualized_volatility != 0
        else 0.0
    )
    max_drawdown = float((cumulative / cumulative.cummax() - 1).min())

    return {
        "total_return": total_return,
        "annualized_return": annualized_return,
        "annualized_volatility": annualized_volatility,
        "sharpe_ratio": sharpe_ratio,
        "max_drawdown": max_drawdown,
    }
