# Market Terminal

Old-school Wall Street style market terminal. Runs on your computer, opens in your browser.

Black screen, amber text, live candles, real data only, paper trading only. Never asks for keys.

## What works now

- Live 1-minute candle chart (Bitcoin default)
- Type ticker (ETH-USD, SOL-USD...) and press Enter
- Last price + change with source and UTC time
- If source is down it says so (never fakes numbers)

## Start

```bash
./start.sh
```

Open http://127.0.0.1:8080

Needs only Python 3.10+.

Pinned: fastapi==0.115.6, uvicorn==0.34.0, httpx==0.28.1
