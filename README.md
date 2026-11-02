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

## Daily email

`.github/workflows/daily-email.yml` runs `send_email.py` every day at 3 PM Toronto time (it adjusts for daylight saving). The email has a summary table grouped by geography, with the full report attached as `market_report.html`.

It needs three repository secrets (Settings → Secrets and variables → Actions → New repository secret):

| Secret | Value |
| --- | --- |
| `SMTP_USER` | The Gmail address that sends the email |
| `SMTP_PASSWORD` | A Gmail [App Password](https://myaccount.google.com/apppasswords) for that account (not your normal password) |
| `EMAIL_TO` | Recipients, comma-separated |

To send one right away, open the Actions tab, pick **Daily market email**, and click **Run workflow**.

To use another provider, also set `SMTP_HOST` and `SMTP_PORT` as environment variables in the workflow. To change the time zone, edit `REPORT_TZ` in the workflow and the two cron lines.

GitHub may start scheduled runs a few minutes late, and it pauses schedules in repositories with no activity for 60 days (re-enable from the Actions tab).
