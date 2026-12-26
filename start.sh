#!/bin/bash
set -e
cd "$(dirname "$0")"
echo "=== Market Terminal ==="
echo "Paper trading only. Real data. No keys needed."
echo ""
python3 -m pip install --user -q -r requirements.txt 2>/dev/null || pip3 install --user -q -r requirements.txt 2>/dev/null || true
echo "Starting server on http://127.0.0.1:8080"
echo "Press Ctrl+C to stop."
echo ""
cd backend
python3 -m uvicorn server:app --host 127.0.0.1 --port 8080
