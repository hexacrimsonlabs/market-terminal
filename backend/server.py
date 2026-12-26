#!/usr/bin/env python3
"""
Market Terminal backend.
Real data only. Paper trading only. No keys required.
"""

import time
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, Query
from fastapi.responses import FileResponse, JSONResponse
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

_cache = {}
CACHE_SECONDS = 12

def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

def normalize_crypto(symbol: str) -> str:
    s = symbol.upper().strip().replace("/", "-").replace("_", "-")
    if s.endswith("USDT"):
        s = s.replace("USDT", "-USD")
    if not s.endswith("-USD") and "-" not in s:
        s = s + "-USD"
    return s.replace("--", "-")

@app.get("/")
async def index():
    return FileResponse(FRONTEND / "index.html")

@app.get("/api/health")
async def health():
    return {"status": "ok", "time": now_iso(), "note": "paper trading only"}

@app.get("/api/candles")
async def candles(
    symbol: str = Query("BTC-USD"),
    granularity: int = Query(60),
    limit: int = Query(300),
):
    symbol = normalize_crypto(symbol)
    cache_key = f"candles:{symbol}:{granularity}"
    if cache_key in _cache:
        ts, data = _cache[cache_key]
        if time.time() - ts < CACHE_SECONDS:
            data = dict(data)
            data["cached"] = True
            return data

    url = f"https://api.exchange.coinbase.com/products/{symbol}/candles"
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            r = await client.get(url, params={"granularity": granularity})
            if r.status_code != 200:
                return JSONResponse(status_code=502, content={
                    "error": f"upstream {r.status_code}",
                    "source": "coinbase public",
                    "time": now_iso(),
                    "message": "Source down or rate limited. Real data only – no fill-in.",
                })
            raw = r.json()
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
        return JSONResponse(status_code=502, content={
            "error": str(e),
            "source": "coinbase public",
            "time": now_iso(),
            "message": "Source unreachable. Showing nothing instead of fake numbers.",
        })

@app.get("/api/ticker")
async def ticker(symbol: str = Query("BTC-USD")):
    symbol = normalize_crypto(symbol)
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
                return JSONResponse(status_code=502, content={
                    "error": f"upstream {r.status_code}",
                    "source": "coinbase",
                    "time": now_iso(),
                })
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
        return JSONResponse(status_code=502, content={
            "error": str(e),
            "source": "coinbase",
            "time": now_iso(),
        })

@app.get("/api/watchlist")
async def watchlist(symbols: str = Query("BTC-USD,ETH-USD,SOL-USD")):
    """Return live prices for a comma-separated list of symbols. Real data only."""
    syms = [s.strip() for s in symbols.split(",") if s.strip()]
    results = []
    async with httpx.AsyncClient(timeout=8.0) as client:
        for raw in syms[:20]:
            symbol = normalize_crypto(raw)
            cache_key = f"ticker:{symbol}"
            if cache_key in _cache and time.time() - _cache[cache_key][0] < 8:
                results.append(_cache[cache_key][1])
                continue
            try:
                r = await client.get(f"https://api.exchange.coinbase.com/products/{symbol}/ticker")
                if r.status_code == 200:
                    d = r.json()
                    item = {
                        "symbol": symbol,
                        "price": float(d.get("price", 0)),
                        "bid": float(d.get("bid", 0)),
                        "ask": float(d.get("ask", 0)),
                        "volume": float(d.get("volume", 0)),
                        "source": "coinbase public REST",
                        "time": now_iso(),
                        "ok": True,
                    }
                    _cache[cache_key] = (time.time(), item)
                    results.append(item)
                else:
                    results.append({
                        "symbol": symbol,
                        "error": f"upstream {r.status_code}",
                        "source": "coinbase",
                        "time": now_iso(),
                        "ok": False,
                    })
            except Exception as e:
                results.append({
                    "symbol": symbol,
                    "error": str(e),
                    "source": "coinbase",
                    "time": now_iso(),
                    "ok": False,
                })
    return {"items": results, "time": now_iso()}

@app.get("/api/orderbook")
async def orderbook(symbol: str = Query("BTC-USD"), level: int = Query(2)):
    """Simple order book depth from Coinbase. Real data only."""
    symbol = normalize_crypto(symbol)
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            r = await client.get(f"https://api.exchange.coinbase.com/products/{symbol}/book", params={"level": level})
            if r.status_code != 200:
                return JSONResponse(status_code=502, content={
                    "error": f"upstream {r.status_code}",
                    "source": "coinbase public",
                    "time": now_iso(),
                })
            d = r.json()
            bids = [[float(p), float(s)] for p, s in d.get("bids", [])[:12]]
            asks = [[float(p), float(s)] for p, s in d.get("asks", [])[:12]]
            bid_total = sum(s for _, s in bids)
            ask_total = sum(s for _, s in asks)
            return {
                "symbol": symbol,
                "bids": bids,
                "asks": asks,
                "bid_total": bid_total,
                "ask_total": ask_total,
                "imbalance": (bid_total - ask_total) / (bid_total + ask_total) if (bid_total + ask_total) > 0 else 0,
                "source": "coinbase public REST",
                "time": now_iso(),
            }
    except Exception as e:
        return JSONResponse(status_code=502, content={
            "error": str(e),
            "source": "coinbase",
            "time": now_iso(),
        })

@app.get("/api/trades")
async def trades(symbol: str = Query("BTC-USD"), min_size: float = Query(1.0)):
    """Recent trades above min_size (in base currency). Real data only."""
    symbol = normalize_crypto(symbol)
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            r = await client.get(f"https://api.exchange.coinbase.com/products/{symbol}/trades", params={"limit": 100})
            if r.status_code != 200:
                return JSONResponse(status_code=502, content={
                    "error": f"upstream {r.status_code}",
                    "source": "coinbase public",
                    "time": now_iso(),
                })
            raw = r.json()
            big = []
            for t in raw:
                size = float(t.get("size", 0))
                if size >= min_size:
                    big.append({
                        "time": t.get("time"),
                        "side": t.get("side"),
                        "price": float(t.get("price", 0)),
                        "size": size,
                        "trade_id": t.get("trade_id"),
                    })
            return {
                "symbol": symbol,
                "min_size": min_size,
                "trades": big[:30],
                "count": len(big),
                "source": "coinbase public REST",
                "time": now_iso(),
            }
    except Exception as e:
        return JSONResponse(status_code=502, content={
            "error": str(e),
            "source": "coinbase",
            "time": now_iso(),
        })

if __name__ == "__main__":
    import uvicorn
    print("Starting Market Terminal on http://127.0.0.1:8080")
    print("Paper trading only. Real data. No keys required.")
    uvicorn.run(app, host="0.0.0.0", port=8080, log_level="info")
