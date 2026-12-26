# Market Terminal

Old-school Wall Street style market terminal. Runs on your computer, opens in your browser.

Black screen · amber text · live candles · real data only · paper trading only · never asks for keys

## What works now

- Live 1-minute candle chart (type ticker + Enter)
- Editable **Watchlist** (add/remove, click to open chart, prices from Coinbase)
- **Order Book** with bid/ask depth and who is heavier (buyers vs sellers)
- Last price + change with source and exact UTC time
- If a source is down it says so (never invents numbers)

## Start (Windows)

Double-click `start.bat`  
or in Command Prompt:

```cmd
start.bat
```

If port 8080 is busy:

```cmd
cd backend
python -m uvicorn server:app --host 127.0.0.1 --port 8081
```

Then open http://127.0.0.1:8081

## Start (Mac / Linux)

```bash
chmod +x start.sh
./start.sh
```

## Requirements

Python 3.10+ only.

Pinned packages: fastapi==0.115.6, uvicorn==0.34.0, httpx==0.28.1

## Data

Coinbase public REST (no key). Source name + timestamp shown next to every number.

## Still coming

Whale trades · Stocks daily change · SEC filings · DeFi TVL · Strategy tester · AI analysts desk
