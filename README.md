# Market Checker

Shows how far major stock indices are below their 52-week high, as a web page that opens in your browser.

Markets: S&P/TSX Composite, S&P 500, NASDAQ Composite, FTSE 100, DAX, Nikkei 225, Hang Seng, NIFTY 50 (NSE), SENSEX (BSE), grouped into North America, Europe and Asia.

## Run it on Windows

Double-click `Check Markets.bat`. The first run installs the `yfinance` package. The report is saved as `market_report.html` next to the script and opens in your browser.

## How it works

- Prices come from Yahoo Finance via [yfinance](https://pypi.org/project/yfinance/).
- The 52-week high is the highest intraday price over the past year.
- "Current" is the latest price (live during market hours, otherwise the last close).

To add, remove or regroup markets, edit `INDICES` and `GEOGRAPHIES` at the top of `market_drawdown.py`.
