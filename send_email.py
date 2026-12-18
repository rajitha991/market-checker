"""
Email the market drawdown report.

Builds an email-friendly summary table (grouped by geography) and attaches
the full interactive report as market_report.html.

Settings come from environment variables:
  SMTP_USER       sender address, e.g. you@gmail.com (required)
  SMTP_PASSWORD   SMTP password; for Gmail use an App Password (required)
  EMAIL_TO        comma-separated recipients (required)
  SMTP_HOST       default smtp.gmail.com
  SMTP_PORT       default 465 (SSL)
  REPORT_TZ       time zone shown in the subject/heading, default America/Toronto
"""
import html
import os
import smtplib
import sys
from datetime import datetime
from email.message import EmailMessage
from email.utils import make_msgid
from zoneinfo import ZoneInfo

from market_drawdown import GEOGRAPHIES, GEO_OF, build_report, fetch_all, status

COLORS = {
    "at-high": "#16a34a",
    "near": "#65a30d",
    "dip": "#d97706",
    "correction": "#ea580c",
    "bear": "#dc2626",
}

TD = "padding:8px 10px;border-bottom:1px solid #e4e7ec;"


def chart_png(rows):
    """The 1-year return chart as PNG bytes, or None if it can't be drawn.
    A chart problem should never stop the email from going out."""
    try:
        from return_chart import return_chart_png
        return return_chart_png(rows)
    except Exception as exc:
        print(f"Could not draw the 1-year return chart ({exc}); sending without it.")
        return None


def email_html(rows, now, chart_cid=None):
    e = html.escape
    parts = [
        '<div style="font-family:Segoe UI,Arial,sans-serif;color:#1b1f24;max-width:640px">',
        '<h2 style="margin:0 0 4px">How far are markets from their 52-week high?</h2>',
        f'<p style="margin:0 0 16px;color:#667085">{now:%A, %d %B %Y, %I:%M %p %Z} &middot; Data: Yahoo Finance</p>',
    ]
    for geo in GEOGRAPHIES:
        grp = [r for r in rows if GEO_OF[r[2]] == geo]
        if not grp:
            continue
        good = [r[4]["pct_down"] for r in grp if r[4]]
        avg = f"avg &minus;{sum(good) / len(good):.2f}%" if good else "no data"
        parts.append(
            f'<h3 style="margin:20px 0 6px">{e(geo)} '
            f'<span style="font-weight:normal;color:#667085;font-size:14px">{avg}</span></h3>'
        )
        parts.append(
            '<table cellpadding="0" cellspacing="0" style="border-collapse:collapse;width:100%;'
            'table-layout:fixed;font-size:14px">'
            f'<tr style="color:#667085;text-align:left"><th width="21%" style="{TD}">Index</th>'
            f'<th width="16%" style="{TD}text-align:right">Down from high</th>'
            f'<th width="12%" style="{TD}text-align:right">Today</th>'
            f'<th width="12%" style="{TD}text-align:right">1-yr return</th>'
            f'<th width="13%" style="{TD}text-align:right">Current</th>'
            f'<th width="13%" style="{TD}text-align:right">52-wk high</th>'
            f'<th width="13%" style="{TD}text-align:right">High on</th></tr>'
        )
        for region, name, _t, _c, d, err in grp:
            if err:
                parts.append(
                    f'<tr><td style="{TD}"><b>{e(name)}</b><br><span style="color:#667085">{e(region)}</span></td>'
                    f'<td colspan="6" style="{TD}color:#667085">Could not fetch data</td></tr>'
                )
                continue
            cls, label = status(d["pct_down"])
            c = COLORS[cls]
            yr = d["year_return"]
            yc = "#16a34a" if yr >= 0 else "#dc2626"
            dc = d["day_change"]
            dcc = "#16a34a" if dc >= 0 else "#dc2626"
            # Flag markets whose latest session isn't today (holiday or no data yet).
            stale = (
                f'<br><span style="font-size:11px;font-weight:normal;color:#667085">{d["as_of"]:%d %b}</span>'
                if d["as_of"] != now.date() else ""
            )
            parts.append(
                f'<tr><td style="{TD}"><b>{e(name)}</b><br><span style="color:#667085">{e(region)}</span></td>'
                f'<td style="{TD}text-align:right;color:{c};font-weight:bold;font-size:16px">'
                f'&minus;{d["pct_down"]:.2f}%<br><span style="font-size:12px;font-weight:normal">{label}</span></td>'
                f'<td style="{TD}text-align:right;color:{dcc};font-weight:bold">{dc:+.2f}%{stale}</td>'
                f'<td style="{TD}text-align:right;color:{yc};font-weight:bold">{yr:+.2f}%</td>'
                f'<td style="{TD}text-align:right">{d["current"]:,.2f}</td>'
                f'<td style="{TD}text-align:right">{d["high"]:,.2f}</td>'
                f'<td style="{TD}text-align:right">{d["high_date"]:%d %b %Y}</td></tr>'
            )
        parts.append("</table>")
    if chart_cid:
        parts.append(
            '<h3 style="margin:24px 0 6px">1-year return</h3>'
            f'<img src="cid:{chart_cid[1:-1]}" width="640" alt="1-year return chart for each index" '
            'style="display:block;width:100%;max-width:640px;height:auto;border:0">'
        )
    parts.append(
        '<p style="margin-top:20px;color:#667085;font-size:12px">The 52-week high is the highest intraday '
        "price over the past year. Today is the change from the previous close to the latest close; a date "
        "under it means that market didn't trade today, so it shows its last session. The 1-year return is the price change from the close one year ago "
        "(index level only, dividends not included). Open the attached market_report.html for charts.</p></div>"
    )
    return "".join(parts)


def email_text(rows):
    lines = []
    for geo in GEOGRAPHIES:
        lines.append(f"\n{geo}")
        for region, name, _t, _c, d, err in rows:
            if GEO_OF[_t] != geo:
                continue
            lines.append(f"  {name:<20} " + (
                "could not fetch data" if err
                else f"-{d['pct_down']:.2f}% from high   today {d['day_change']:+.2f}%   1-yr {d['year_return']:+.2f}%"
            ))
    return "Market drawdown from 52-week high, with today's and 1-year return\n" + "\n".join(lines)


def main():
    missing = [k for k in ("SMTP_USER", "SMTP_PASSWORD", "EMAIL_TO") if not os.environ.get(k)]
    if missing:
        print("Missing settings: " + ", ".join(missing))
        return 1
    tz = ZoneInfo(os.environ.get("REPORT_TZ") or "America/Toronto")
    now = datetime.now(tz)
    rows = fetch_all()
    ok = [r for r in rows if r[4]]
    if not ok:
        print("No market data could be fetched; not sending an email.")
        return 1

    avg = sum(r[4]["pct_down"] for r in ok) / len(ok)
    msg = EmailMessage()
    msg["Subject"] = f"Markets {now:%a %d %b}: avg -{avg:.2f}% from 52-week high"
    msg["From"] = os.environ["SMTP_USER"]
    msg["To"] = ", ".join(a.strip() for a in os.environ["EMAIL_TO"].split(",") if a.strip())
    msg.set_content(email_text(rows))
    png = chart_png(rows)
    cid = make_msgid(domain="market-checker") if png else None
    msg.add_alternative(email_html(rows, now, cid), subtype="html")
    if png:
        # Attach the chart to the HTML part so it shows inline (Gmail, Yahoo, Outlook).
        msg.get_payload()[1].add_related(png, maintype="image", subtype="png", cid=cid, filename="1yr-return.png")
    msg.add_attachment(
        build_report(rows).encode("utf-8"), maintype="text", subtype="html", filename="market_report.html"
    )

    host = os.environ.get("SMTP_HOST") or "smtp.gmail.com"
    port = int(os.environ.get("SMTP_PORT") or 465)
    if os.environ.get("DRY_RUN"):
        out = os.environ["DRY_RUN"]
        with open(out, "wb") as f:
            f.write(bytes(msg))
        print(f"Dry run: wrote email to {out}")
        return 0
    if port == 465:
        server = smtplib.SMTP_SSL(host, port, timeout=60)
    else:
        server = smtplib.SMTP(host, port, timeout=60)
        server.starttls()
    with server:
        server.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
        server.send_message(msg)
    print(f"Sent to {msg['To']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
