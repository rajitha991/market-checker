"""
Market Drawdown Checker
Shows how far each major index is below its 52-week high, as a web page
that opens in your browser. Data source: Yahoo Finance (via yfinance).
"""
import html
import logging
import os
import sys
import webbrowser
from datetime import datetime
from pathlib import Path

try:
    import yfinance as yf
except ImportError:
    print("The 'yfinance' package is missing. Install it with:  pip install yfinance")
    sys.exit(1)

# Keep yfinance's own warnings out of the console; errors are shown per market.
logging.getLogger("yfinance").setLevel(logging.CRITICAL)

# (Region, display name, Yahoo Finance ticker, country code)
INDICES = [
    ("Canada",    "S&P/TSX Composite", "^GSPTSE", "CA"),
    ("USA",       "S&P 500",           "^GSPC",   "US"),
    ("USA",       "NASDAQ Composite",  "^IXIC",   "US"),
    ("UK",        "FTSE 100",          "^FTSE",   "UK"),
    ("Germany",   "DAX",               "^GDAXI",  "DE"),
    ("Japan",     "Nikkei 225",        "^N225",   "JP"),
    ("Hong Kong", "Hang Seng",         "^HSI",    "HK"),
    ("India",     "NIFTY 50 (NSE)",    "^NSEI",   "IN"),
    ("India",     "SENSEX (BSE)",      "^BSESN",  "IN"),
]

# Geography sections, in display order, and which tickers belong to each.
GEOGRAPHIES = {
    "North America": ["^GSPTSE", "^GSPC", "^IXIC"],
    "Europe":        ["^FTSE", "^GDAXI"],
    "Asia":          ["^N225", "^HSI", "^NSEI", "^BSESN"],
}
GEO_OF = {t: g for g, ts in GEOGRAPHIES.items() for t in ts}

REPORT_FILE = Path(__file__).with_name("market_report.html")


def check(ticker):
    hist = yf.Ticker(ticker).history(period="1y", interval="1d", auto_adjust=False)
    hist = hist.dropna(subset=["Close"])
    if hist.empty:
        raise ValueError("no data returned")
    high = float(hist["High"].max())
    high_date = hist["High"].idxmax().date()
    current = float(hist["Close"].iloc[-1])
    prev = float(hist["Close"].iloc[-2]) if len(hist) > 1 else current
    year_ago = float(hist["Close"].iloc[0])
    return {
        "current": current,
        "high": high,
        "high_date": high_date,
        "as_of": hist.index[-1].date(),
        "pct_down": max(0.0, (high - current) / high * 100),
        "day_change": (current - prev) / prev * 100 if prev else 0.0,
        "year_return": (current - year_ago) / year_ago * 100 if year_ago else 0.0,
        "year_ago_date": hist.index[0].date(),
        "closes": [float(c) for c in hist["Close"].tolist()],
        "dates": [ts.date() for ts in hist.index],
    }


def status(pct):
    if pct < 0.5:
        return "at-high", "At high"
    if pct < 5:
        return "near", "Near high"
    if pct < 10:
        return "dip", "Dip"
    if pct < 20:
        return "correction", "Correction"
    return "bear", "Bear market"


def sparkline(closes, high, w=260, h=56):
    if len(closes) < 2:
        return ""
    lo = min(closes)
    hi = max(max(closes), high)
    rng = (hi - lo) or 1
    step = w / (len(closes) - 1)
    pts = " ".join(f"{i*step:.1f},{h - (c - lo) / rng * h:.1f}" for i, c in enumerate(closes))
    hy = h - (high - lo) / rng * h
    return (
        f'<svg class="spark" viewBox="0 -2 {w} {h+4}" preserveAspectRatio="none" aria-hidden="true">'
        f'<line x1="0" x2="{w}" y1="{hy:.1f}" y2="{hy:.1f}" class="spark-high"/>'
        f'<polyline points="{pts}" class="spark-line"/></svg>'
    )


def card(region, name, flag, d=None, err=None):
    e = html.escape
    if err:
        return (
            f'<article class="card error"><header><span class="flag">{flag}</span>'
            f'<div><h2>{e(name)}</h2><p class="region">{e(region)}</p></div></header>'
            f'<p class="err">Could not fetch data: {e(str(err))[:140]}</p></article>'
        )
    cls, label = status(d["pct_down"])
    bar = min(d["pct_down"], 30) / 30 * 100
    dc = d["day_change"]
    dcls = "up" if dc >= 0 else "down"
    yr = d["year_return"]
    ycls = "up" if yr >= 0 else "down"
    big = f'&minus;{d["pct_down"]:.2f}%'
    return f"""
<article class="card {cls}">
  <header>
    <span class="flag">{flag}</span>
    <div><h2>{e(name)}</h2><p class="region">{e(region)}</p></div>
    <span class="badge">{label}</span>
  </header>
  <div class="big">{big}</div>
  <p class="sub">below 52-week high</p>
  <div class="bar" title="Scale: 0% to 30%+ down"><span style="width:{bar:.1f}%"></span></div>
  {sparkline(d["closes"], d["high"])}
  <dl>
    <div><dt>Current</dt><dd>{d["current"]:,.2f} <small class="{dcls}">{dc:+.2f}%</small></dd></div>
    <div><dt>1-yr return</dt><dd class="{ycls}" title="Since {d["year_ago_date"]:%d %b %Y}">{yr:+.2f}%</dd></div>
    <div><dt>52-wk high</dt><dd>{d["high"]:,.2f}</dd></div>
    <div><dt>High on</dt><dd>{d["high_date"]:%d %b %Y}</dd></div>
    <div><dt>As of</dt><dd>{d["as_of"]:%d %b %Y}</dd></div>
  </dl>
</article>"""


CSS = """
:root{--bg:#f4f5f7;--card:#fff;--text:#1b1f24;--muted:#667085;--line:#e4e7ec;
--green:#16a34a;--lime:#65a30d;--amber:#d97706;--orange:#ea580c;--red:#dc2626}
@media (max-width:400px){.grid{grid-template-columns:1fr}}
@media (prefers-color-scheme:dark){:root{--bg:#0f1115;--card:#181b21;--text:#e8eaed;
--muted:#98a2b3;--line:#2a2f37;--green:#22c55e;--lime:#84cc16;--amber:#f59e0b;--orange:#fb923c;--red:#f87171}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--text);font:15px/1.4 "Segoe UI",system-ui,sans-serif}
main{max-width:1180px;margin:0 auto;padding:28px 16px 40px}
.top h1{margin:0;font-size:26px}
.top p{margin:4px 0 0;color:var(--muted)}
.summary{display:flex;flex-wrap:wrap;gap:12px;margin:20px 0 4px}
.pill{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:10px 16px}
.pill b{display:block;font-size:20px}
.pill span{color:var(--muted);font-size:13px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:16px}
.card{--c:var(--muted);background:var(--card);border:1px solid var(--line);border-top:4px solid var(--c);
border-radius:14px;padding:16px 18px}
.card.at-high{--c:var(--green)}.card.near{--c:var(--lime)}.card.dip{--c:var(--amber)}
.card.correction{--c:var(--orange)}.card.bear{--c:var(--red)}.card.error{--c:var(--muted)}
.card header{display:flex;align-items:center;gap:10px}
.flag{font-size:12px;font-weight:700;letter-spacing:.5px;background:var(--line);border-radius:8px;padding:7px 0;width:36px;text-align:center;flex:none}
.card h2{margin:0;font-size:16px}
.region{margin:0;color:var(--muted);font-size:13px}
.badge{margin-left:auto;font-size:12px;font-weight:600;color:var(--c);
border:1px solid var(--c);border-radius:999px;padding:2px 9px;white-space:nowrap}
.big{font-size:38px;font-weight:700;color:var(--c);margin-top:12px;font-variant-numeric:tabular-nums}
.sub{margin:0 0 10px;color:var(--muted);font-size:13px}
.bar{height:8px;background:var(--line);border-radius:99px;overflow:hidden}
.bar span{display:block;height:100%;background:var(--c);border-radius:99px}
.spark{width:100%;height:56px;margin:12px 0 6px;display:block}
.spark-line{fill:none;stroke:var(--c);stroke-width:2;vector-effect:non-scaling-stroke}
.spark-high{stroke:var(--muted);stroke-dasharray:4 4;stroke-width:1;vector-effect:non-scaling-stroke}
dl{display:grid;grid-template-columns:1fr 1fr;gap:8px 12px;margin:8px 0 0}
dl div{min-width:0}dt{color:var(--muted);font-size:12px}
dd{margin:0;font-weight:600;font-variant-numeric:tabular-nums}
small.up,dd.up{color:var(--green)}small.down,dd.down{color:var(--red)}
.err{color:var(--muted)}
.geo{margin-top:28px}.geo h3{font-size:18px;margin:0 0 12px;display:flex;align-items:baseline;gap:10px;border-bottom:1px solid var(--line);padding-bottom:8px}.geo h3 span{font-size:14px;font-weight:500;color:var(--muted)}
.legend{margin-top:24px;color:var(--muted);font-size:13px}
.legend i{display:inline-block;width:10px;height:10px;border-radius:3px;margin:0 4px 0 12px;vertical-align:-1px}
"""


def build_report(rows):
    ok = [r for r in rows if r[4]]
    sections = []
    for geo in GEOGRAPHIES:
        grp = [r for r in rows if GEO_OF[r[2]] == geo]
        if not grp:
            continue
        good = [r[4]["pct_down"] for r in grp if r[4]]
        avg_txt = f"avg &minus;{sum(good)/len(good):.2f}%" if good else "no data"
        cards_html = "\n".join(card(r[0], r[1], r[3], r[4], r[5]) for r in grp)
        sections.append(
            f'<section class="geo"><h3>{html.escape(geo)} <span>{avg_txt}</span></h3>'
            f'<div class="grid">{cards_html}</div></section>'
        )
    cards = "\n".join(sections)
    if ok:
        avg = sum(r[4]["pct_down"] for r in ok) / len(ok)
        worst = max(ok, key=lambda r: r[4]["pct_down"])
        best = min(ok, key=lambda r: r[4]["pct_down"])
        summary = f"""
<div class="summary">
  <div class="pill"><b>&minus;{avg:.2f}%</b><span>Average drawdown</span></div>
  <div class="pill"><b>{html.escape(worst[1])} &minus;{worst[4]["pct_down"]:.2f}%</b><span>Furthest from high</span></div>
  <div class="pill"><b>{html.escape(best[1])} &minus;{best[4]["pct_down"]:.2f}%</b><span>Closest to high</span></div>
</div>"""
    else:
        summary = '<div class="summary"><div class="pill"><b>No data</b><span>Check your internet connection</span></div></div>'
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Market Drawdown</title><style>{CSS}</style></head>
<body><main>
<div class="top"><h1>How far are markets from their 52-week high?</h1>
<p>Updated {datetime.now():%A, %d %B %Y at %I:%M %p} &middot; Data: Yahoo Finance</p></div>
{summary}
{cards}
<p class="legend">Colours:
<i style="background:var(--green)"></i>At high (&lt;0.5%)
<i style="background:var(--lime)"></i>Near (&lt;5%)
<i style="background:var(--amber)"></i>Dip (5&ndash;10%)
<i style="background:var(--orange)"></i>Correction (10&ndash;20%)
<i style="background:var(--red)"></i>Bear (20%+).
&ldquo;Current&rdquo; is the latest price (live during market hours, otherwise last close); the 52-week high is the highest intraday price over the past year (dashed line on the chart); the 1-year return is the price change from the close one year ago (index level only, dividends not included).</p>
</main></body></html>"""


def fetch_all(verbose=True):
    """Fetch every index. Returns rows of (region, name, ticker, code, data, error)."""
    if verbose:
        print("Fetching market data...")
    rows = []
    for region, name, ticker, code in INDICES:
        try:
            d = check(ticker)
            rows.append((region, name, ticker, code, d, None))
            if verbose:
                print(f"  {name:<20} -{d['pct_down']:.2f}% from high   today {d['day_change']:+.2f}%   1-yr {d['year_return']:+.2f}%")
        except Exception as e:
            rows.append((region, name, ticker, code, None, e))
            if verbose:
                print(f"  {name:<20} could not fetch data ({e})")
    return rows


def main():
    rows = fetch_all()
    REPORT_FILE.write_text(build_report(rows), encoding="utf-8")
    print(f"\nOpening {REPORT_FILE}")
    if not os.environ.get("NO_BROWSER"):
        webbrowser.open(REPORT_FILE.resolve().as_uri())
    return 0 if any(r[4] for r in rows) else 1

if __name__ == "__main__":
    sys.exit(main())
