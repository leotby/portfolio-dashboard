# Snapshot definition and in-memory store: holds tickers, date range, daily Adj Close prices, EURUSD series, and fetched_at timestamp

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

import pandas as pd


@dataclass
class Snapshot:
    tickers: list[str]
    fx_tickers: list[str]
    start_date: str
    end_date: str
    prices: dict[str, pd.Series]           # Adj Close per ticker, date-indexed
    eurusd: pd.Series                      # EURUSD=X daily close, date-indexed
    eurgbp: pd.Series                      # EURGBP=X daily close, date-indexed
    benchmark_prices: dict[str, pd.Series] # raw Adj Close for benchmark tickers
    fetched_at: datetime                   # UTC timestamp of snapshot creation
    warnings: list[str] = field(default_factory=list)  # non-fatal issues


# ---------------------------------------------------------------------------
# Module-level in-memory store
# ---------------------------------------------------------------------------

current_snapshot: Optional[Snapshot] = None


def set_snapshot(s: Snapshot) -> None:
    """Store a new snapshot in memory, replacing any previous one."""
    global current_snapshot
    current_snapshot = s


def get_snapshot() -> Snapshot:
    """Return the current snapshot, or raise if none has been loaded yet."""
    if current_snapshot is None:
        raise RuntimeError(
            "No snapshot available. Please run Refresh Market Data first."
        )
    return current_snapshot
