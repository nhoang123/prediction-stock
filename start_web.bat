@echo off
echo ============================================================
echo    VIETNAMESE STOCK PREDICTION SYSTEM - WEB APPLICATION
echo ============================================================
echo.

cd /d "d:\HKI_2025_Class 16-06\ChuyenDoiSo\BTLChuyenDoiSo\src\web"

echo [1/3] Checking Python installation...
python --version
if errorlevel 1 (
    echo ERROR: Python not found! Please install Python 3.11+
    pause
    exit /b 1
)

echo.
echo [2/3] Checking dependencies...
python -c "import flask, flask_apscheduler, pandas, sqlalchemy" 2>nul
if errorlevel 1 (
    echo WARNING: Some dependencies missing. Installing...
    pip install flask flask-apscheduler pandas sqlalchemy
)

echo.
echo [3/3] Starting web application...
echo.
echo ============================================================
echo   Web Server: http://localhost:5000
echo   Auto Crawl: Every 6 hours
echo   Press Ctrl+C to stop
echo ============================================================
echo.

python app.py
