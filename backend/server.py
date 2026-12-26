#!/usr/bin/env python3
"""
Simple market terminal backend.
Serves the frontend and proxies real public market data.
No keys, no real orders, paper only.
"""

import json
import time
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, Query
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import httpx

app = FastAPI(title="Market Terminal")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"

# In-memory simple cache to avoid hammering public APIs
_cache = {}
CACHE_SECONDS = 15

def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

@app.get("/")
async def index():
    return FileResponse(FRONTEND / "index.html")

@app.get("/api/health")
async def health():
    return {"status": "ok", "time": now_iso(), "note": "paper trading only"}

@app.get("/api/candles")
async def candles(
    symbol: str = Query("BTC-USD", description="e.g. BTC-USD, ETH-USD"),
    granularity: int = Query(60, description="seconds: 60=1m, 300=5m, 3600=1h"),
    limit: int = Query(300),
):
    """Fetch OHLCV candles from Coinbase public API. Real data only."""
    symbol = symbol.upper().replace("USDT", "-USD").replace("USD", "-USD")
    if not symbol.endswith("-USD"):
        symbol = symbol + "-USD"
    # Coinbase product ids look like BTC-USD
    symbol = symbol.replace("--", "-")

    cache_key = f"candles:{symbol}:{granularity}"
    if cache_key in _cache:
        ts, data = _cache[cache_key]
        if time.time() - ts < CACHE_SECONDS:
            data["cached"] = True
            return data

    url = f"https://api.exchange.coinbase.com/products/{symbol}/candles"
    params = {"granularity": granularity}
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            r = await client.get(url, params=params)
            if r.status_code != 200:
                return JSONResponse(
                    status_code=502,
                    content={
                        "error": f"upstream {r.status_code}",
                        "source": "coinbase public",
                        "time": now_iso(),
                        "message": "Source down or rate limited. Real data only – no fill-in.",
                    },
                )
            raw = r.json()
            # Coinbase returns [time, low, high, open, close, volume] newest first
            candles = []
            for row in reversed(raw[-limit:]):
                t, low, high, open_, close, vol = row
                candles.append({
                    "time": int(t),
                    "open": float(open_),
                    "high": float(high),
                    "low": float(low),
                    "close": float(close),
                    "volume": float(vol),
                })
            result = {
                "symbol": symbol,
                "granularity": granularity,
                "candles": candles,
                "source": "coinbase public REST",
                "time": now_iso(),
                "count": len(candles),
            }
            _cache[cache_key] = (time.time(), result)
            return result
    except Exception as e:
        return JSONResponse(
            status_code=502,
            content={
                "error": str(e),
                "source": "coinbase public",
                "time": now_iso(),
                "message": "Source unreachable. Showing nothing instead of fake numbers.",
            },
        )

@app.get("/api/ticker")
async def ticker(symbol: str = Query("BTC-USD")):
    symbol = symbol.upper().replace("USDT", "-USD")
    if not symbol.endswith("-USD"):
        symbol = symbol + "-USD"
    symbol = symbol.replace("--", "-")

    cache_key = f"ticker:{symbol}"
    if cache_key in _cache:
        ts, data = _cache[cache_key]
        if time.time() - ts < 5:
            return data

    url = f"https://api.exchange.coinbase.com/products/{symbol}/ticker"
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            r = await client.get(url)
            if r.status_code != 200:
                return JSONResponse(
                    status_code=502,
                    content={"error": f"upstream {r.status_code}", "source": "coinbase", "time": now_iso()},
                )
            d = r.json()
            result = {
                "symbol": symbol,
                "price": float(d.get("price", 0)),
                "bid": float(d.get("bid", 0)),
                "ask": float(d.get("ask", 0)),
                "volume": float(d.get("volume", 0)),
                "source": "coinbase public REST",
                "time": now_iso(),
            }
            _cache[cache_key] = (time.time(), result)
            return result
    except Exception as e:
        return JSONResponse(
            status_code=502,
            content={"error": str(e), "source": "coinbase", "time": now_iso()},
        )

if __name__ == "__main__":
    import uvicorn
    print("Starting Market Terminal on http://127.0.0.1:8080")
    print("Paper trading only. Real data. No keys required.")
    uvicorn.run(app, host="0.0.0.0", port=8080, log_level="info")
