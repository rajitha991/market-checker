"""
1-year return chart for the daily email.

Draws one small panel per index (same order as the email tables) showing the
cumulative price return over the past year, all on the same % scale so the
panels can be compared at a glance. Returns PNG bytes, or None if there is no
data to plot.
"""
import io

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

SURFACE = "#ffffff"
INK = "#1b1f24"
MUTED = "#667085"
GRID = "#e4e7ec"
LINE = "#2a78d6"
UP = "#16a34a"
DOWN = "#dc2626"


def return_chart_png(rows, cols=3):
    """rows: output of market_drawdown.fetch_all()."""
    panels = [r for r in rows if r[4] and len(r[4].get("closes", [])) > 1 and r[4].get("dates")]
    if not panels:
        return None

    series = []
    for _region, name, _t, _c, d, _e in panels:
        base = d["closes"][0]
        pct = [(c - base) / base * 100 for c in d["closes"]]
        series.append((name, d["dates"], pct, d["year_return"]))

    lo = min(min(p) for _, _, p, _ in series)
    hi = max(max(p) for _, _, p, _ in series)
    pad = max((hi - lo) * 0.08, 1)
    lo, hi = min(lo, 0) - pad, max(hi, 0) + pad

    plt.rcParams["font.family"] = "DejaVu Sans"
    n = len(series)
    nrows = -(-n // cols)
    fig, axes = plt.subplots(
        nrows, cols, figsize=(6.4, 1.75 * nrows + 0.35), dpi=200, sharey=True, squeeze=False
    )
    fig.patch.set_facecolor(SURFACE)

    for ax in axes.flat[n:]:
        ax.axis("off")

    for ax, (name, dates, pct, yr) in zip(axes.flat, series):
        ax.set_facecolor(SURFACE)
        ax.axhline(0, color=MUTED, lw=0.8, ls=(0, (3, 3)), zorder=1)
        ax.fill_between(dates, pct, 0, color=LINE, alpha=0.10, lw=0, zorder=1)
        ax.plot(dates, pct, color=LINE, lw=1.4, solid_capstyle="round", zorder=2)
        ax.plot(dates[-1], pct[-1], "o", ms=3.5, color=LINE, mec=SURFACE, mew=1, zorder=3, clip_on=False)
        ax.set_ylim(lo, hi)
        ax.set_xlim(dates[0], dates[-1])

        ax.text(0, 1.06, name, transform=ax.transAxes, fontsize=7.5, color=INK, ha="left", va="bottom")
        ax.text(
            1, 1.06, f"{yr:+.1f}%", transform=ax.transAxes, fontsize=8, fontweight="bold",
            color=UP if yr >= 0 else DOWN, ha="right", va="bottom",
        )

        ax.grid(axis="y", color=GRID, lw=0.6, zorder=0)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(GRID)
        ax.tick_params(axis="both", labelsize=6, colors=MUTED, length=0, pad=2)
        ax.yaxis.set_major_locator(plt.MaxNLocator(4))
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _p: f"{v:+.0f}%" if v else "0%"))
        ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(1, 4, 7, 10)))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %y"))

    fig.text(0.01, 0.995, "Price change since one year ago (same scale on every chart)",
             fontsize=8, color=MUTED, ha="left", va="top")
    fig.tight_layout(rect=(0, 0, 1, 0.97), h_pad=1.4, w_pad=1.0)

    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor=SURFACE)
    plt.close(fig)
    return buf.getvalue()
