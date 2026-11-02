@echo off
title Market Drawdown Checker
cd /d "%~dp0"

python -c "import yfinance" 2>nul
if errorlevel 1 (
    echo Installing the yfinance package, one time only...
    python -m pip install --quiet yfinance
)

python market_drawdown.py
if errorlevel 1 (
    echo.
    echo Something went wrong. See the messages above.
    pause
)
