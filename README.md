# Portfolio Allocation Dashboard

A local portfolio analytics tool built with FastAPI and vanilla JS.
All performance metrics are expressed in EUR (base currency).

---

## Requirements

- Python 3.10+
- pip

---

## Installation

```bash
# 1. Navigate to the project root
cd portfolio-dashboard

# 2. Create and activate a virtual environment
python -m venv venv
source venv/bin/activate        # macOS/Linux
# venv\Scripts\activate         # Windows

# 3. Install dependencies
pip install -r requirements.txt
```

---

## Running the App

```bash
# Start the FastAPI backend (from the project root)
uvicorn backend.main:app --reload --port 8000
```

Then open your browser at:

```
http://localhost:8000
```

The frontend is served statically by FastAPI — no separate dev server needed.

---

## Architecture Overview

```
portfolio-dashboard/
├── backend/
│   ├── main.py              # FastAPI app entry point, route declarations
│   ├── data_manager.py      # ONLY place where yfinance is called
│   ├── portfolio_engine.py  # Return computation — reads snapshot only, never fetches
│   ├── fx_handler.py        # USD→EUR conversion via EURUSD=X time series
│   ├── benchmark.py         # Benchmark portfolio (same engine as user portfolio)
│   ├── snapshot.py          # In-memory snapshot: prices, FX, tickers, date range
│   └── models.py            # Pydantic request/response schemas
├── frontend/
│   ├── index.html           # Single-page UI shell
│   ├── style.css            # Dashboard styling
│   └── app.js               # API calls, state management, chart rendering
├── requirements.txt
└── README.md
```

### Key Architecture Rules

| Rule | Detail |
|------|--------|
| Single data source | `data_manager.py` is the **only** file that calls yfinance |
| Snapshot-driven engine | `portfolio_engine.py` reads from the snapshot — never fetches |
| FX pipeline | `price_EUR = price_USD / EURUSD` applied **before** computing returns |
| Return methodology | Adj Close only (total return, dividends included) |
| Base currency | EUR — all metrics expressed in EUR |
| Benchmark parity | Benchmark uses the identical engine and FX pipeline as the portfolio |

---

## Dependencies

| Package | Role |
|---------|------|
| `fastapi` | Backend API framework |
| `uvicorn` | ASGI server |
| `yfinance` | Market data source |
| `pandas` | Time series manipulation |
| `numpy` | Numerical computations |
| `pydantic` | Request/response validation |
| `requests` | HTTP utility |
