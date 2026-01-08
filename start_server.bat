@echo off
echo ========================================
echo ZDM Crawler - Starting Server
echo ========================================
echo.
echo Server will start at: http://localhost:9527
echo.
echo Press Ctrl+C to stop the server
echo.
python -m uvicorn app.main:app --host 0.0.0.0 --port 9527 --reload
