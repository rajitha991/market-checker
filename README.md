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

`.github/workflows/daily-email.yml` runs `send_email.py`, which emails a summary table grouped by geography with the full report attached as `market_report.html`. [cron-job.org](https://cron-job.org) starts it every day at 4 PM Toronto time by calling GitHub's API. GitHub's own scheduler isn't used because free-tier scheduled runs can start late or be skipped.

### Email secrets

Add these repository secrets (Settings → Secrets and variables → Actions → New repository secret):

| Secret | Value |
| --- | --- |
| `SMTP_USER` | The Gmail address that sends the email |
| `SMTP_PASSWORD` | A Gmail [App Password](https://myaccount.google.com/apppasswords) for that account (not your normal password) |
| `EMAIL_TO` | Recipients, comma-separated |

To send one by hand, open the Actions tab, pick **Daily market email**, and click **Run workflow**.

### cron-job.org setup

1. Create a GitHub fine-grained token at <https://github.com/settings/personal-access-tokens/new>. Under Repository access, pick **Only select repositories** → `market-checker`. Under Permissions, set **Actions** to **Read and write**. Copy the token.
2. On cron-job.org, create a cron job:
   - **URL:** `https://api.github.com/repos/rajitha991/market-checker/actions/workflows/daily-email.yml/dispatches`
   - **Schedule:** every day at 16:00, time zone `America/Toronto`
   - **Advanced → Request method:** `POST`
   - **Advanced → Headers:**
     - `Authorization`: `Bearer <your token>`
     - `Accept`: `application/vnd.github+json`
     - `X-GitHub-Api-Version`: `2022-11-28`
     - `Content-Type`: `application/json`
   - **Advanced → Request body:** `{"ref":"main"}`
3. Use **Test run**. A `204 No Content` response means the email workflow has started.

Fine-grained tokens expire, so renew the token on GitHub and paste the new one into the cron job before its expiry date.
