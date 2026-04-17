# FastAPI app entry point: declares all API routes and wires together the backend modules

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from benchmark import compute_benchmark
from data_manager import ASSET_CURRENCY, ASSET_METADATA, refresh
from models import AnalyzeRequest, BenchmarkRequest, RefreshRequest
from portfolio_engine import compute_cumulative_performance, compute_metrics
from snapshot import get_snapshot

# ---------------------------------------------------------------------------
# App initialisation
# ---------------------------------------------------------------------------

app = FastAPI(title="Portfolio Allocation Dashboard", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5500",
        "http://127.0.0.1:5500",
        "http://localhost:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.post("/refresh")
def route_refresh(body: RefreshRequest):
    """
    Fetch market data for the requested tickers and date range.
    Stores the result as the active in-memory snapshot.
    """
    try:
        snapshot = refresh(
            tickers=body.tickers,
            start_date=body.start_date,
            end_date=body.end_date,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return {
        "status": "ok",
        "tickers": snapshot.tickers,
        "start_date": snapshot.start_date,
        "end_date": snapshot.end_date,
        "fetched_at": snapshot.fetched_at.isoformat(),
        "trading_days": len(snapshot.eurusd),
        "warnings": snapshot.warnings,
    }


@app.post("/analyze")
def route_analyze(body: AnalyzeRequest):
    """
    Compute portfolio metrics and cumulative performance for the given weights.
    Requires a snapshot to be loaded first via POST /refresh.
    """
    try:
        metrics = compute_metrics(body.weights)
        cumulative = compute_cumulative_performance(body.weights)
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return {
        "metrics": metrics,
        "cumulative_performance": {
            "dates": [d.strftime("%Y-%m-%d") for d in cumulative.index],
            "values": [round(v, 6) for v in cumulative.tolist()],
        },
    }


@app.get("/snapshot/status")
def route_snapshot_status():
    """
    Return metadata about the currently loaded snapshot.
    Always returns HTTP 200 — never raises.
    """
    try:
        snapshot = get_snapshot()
        return {
            "snapshot_loaded": True,
            "tickers": snapshot.tickers,
            "fetched_at": snapshot.fetched_at.isoformat(),
            "warnings": snapshot.warnings,
        }
    except RuntimeError:
        return {
            "snapshot_loaded": False,
            "tickers": None,
            "fetched_at": None,
            "warnings": None,
        }


@app.get("/assets")
def route_assets():
    """
    Return the full supported asset universe with metadata.
    No snapshot required — always returns 200.
    """
    assets = [
        {
            "ticker":   ticker,
            "name":     meta["name"],
            "category": meta["category"],
            "currency": ASSET_CURRENCY.get(ticker, "???"),
        }
        for ticker, meta in ASSET_METADATA.items()
    ]
    return {"assets": assets}


@app.post("/benchmark")
def route_benchmark(body: BenchmarkRequest):
    """
    Compute cumulative EUR performance for a benchmark ticker.
    Requires a snapshot to be loaded first via POST /refresh.
    """
    try:
        result = compute_benchmark(body.ticker)
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return result


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
