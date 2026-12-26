@echo off
echo === Market Terminal ===
echo Paper trading only. Real data. No keys needed.
echo.
python -m pip install -q fastapi==0.115.6 uvicorn==0.34.0 httpx==0.28.1
echo Starting server...
echo Open your browser to:  http://127.0.0.1:8080
echo (If port busy try 8081)
echo Press Ctrl+C to stop.
echo.
cd backend
python -m uvicorn server:app --host 127.0.0.1 --port 8080
