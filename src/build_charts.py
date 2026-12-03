"""P32 — the four storytelling charts (matplotlib renders, not screenshots).

The same four charts the Power BI build guide tells the client to
build — rendered here from the database so the repo shows the
pack's shape before anyone opens Power BI:
  monthly_revenue_trend.png — monthly net revenue vs target, with
      the June dip and the August recovery annotated
  category_revenue_vs_margin.png — revenue bars + margin markers:
      the counter-intuitive finding (biggest revenue, lowest margin)
  channel_share_conversion.png — channel revenue share (stacked)
      + Online conversion % (the June collapse, the recovery)
  top5_before_after.png — top 5 products, first half vs second half

Usage:  python3 src/build_charts.py
"""
import json
import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "processed" / "sutlej.db"
OUT = ROOT / "outputs"

GREEN = "#1F7A3A"
AMBER = "#C77D00"
RED = "#B3261E"
NAVY = "#1F3864"
TEAL = "#2E7D6F"
GREY = "#6B7280"
LIGHT = "#E8EDF3"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.edgecolor": "#CBD5E1",
    "axes.labelcolor": "#1F2937",
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "axes.titlecolor": NAVY,
    "figure.facecolor": "white",
})


def pkr_m(x, _pos=None):
    if x >= 1_000_000:
        return f"PKR {x / 1_000_000:.1f}M"
    return f"PKR {x / 1_000:.0f}k"


def main():
    s = json.loads((ROOT / "outputs" / "summary.json").read_text())
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    months = [dict(r) for r in conn.execute(
        "SELECT k.*, t.revenue_target_pkr FROM monthly_kpi k "
        "JOIN monthly_targets t ON t.month = k.month ORDER BY k.month")]
    cats = s["category_mix_annual"]
    chan = s["channels_monthly"]

    labels = [m["month"][5:] + "/" + m["month"][2:4] for m in months]
    short = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
             "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    dip_i = next(i for i, m in enumerate(months)
                 if m["month"] == s["dip"]["month"])
    turn_i = next(i for i, m in enumerate(months) if m["month"] == "2026-08")

    # ---- 1. monthly revenue trend, dip + recovery annotated ----
    fig, ax = plt.subplots(figsize=(10, 4.4))
    rev = [m["net_revenue_pkr"] for m in months]
    bar_colors = [RED if i == dip_i else
                  (TEAL if i >= turn_i else "#9DB8D2") for i in range(12)]
    ax.bar(labels, rev, color=bar_colors, width=0.65, label="Net revenue")
    ax.plot(labels, [m["revenue_target_pkr"] for m in months],
            color=NAVY, marker="o", ms=4, lw=2, label="Target")
    ax.set_title("Sutlej Store — monthly net revenue vs target (SAMPLE, 2026)")
    ax.yaxis.set_major_formatter(FuncFormatter(pkr_m))
    ax.set_ylabel("Net revenue")
    ax.grid(axis="y", color=LIGHT, lw=0.8)
    ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.annotate(f"The dip: Jun {s['dip']['revenue_mom_pct']:.1f}%\n"
                f"courier disruption",
                xy=(dip_i, rev[dip_i]), xytext=(dip_i - 3.2, rev[dip_i] + 260_000),
                fontsize=9, color=RED, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color=RED, lw=1.2))
    ax.annotate("Recovery: Online +\nsecond courier (Aug)",
                xy=(turn_i, rev[turn_i]), xytext=(turn_i + 1.6, rev[turn_i] + 220_000),
                fontsize=9, color=TEAL, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color=TEAL, lw=1.2))
    ax.legend(frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(OUT / "monthly_revenue_trend.png", dpi=150)
    plt.close(fig)

    # ---- 2. category revenue vs margin (the counter-intuitive finding) ----
    cat_names = [c["category"] for c in cats]
    cat_rev = [c["net_revenue_pkr"] for c in cats]
    # Exact margins from the unrounded profit/revenue: the 2dp margin_pct
    # rounds Clothing to 37.95, but the exact value is 37.9469% — marker
    # labels at 1dp must read 37.9%, matching the workbook, not 38.0%.
    cat_margin = [100.0 * c["gross_profit_pkr"] / c["net_revenue_pkr"]
                  for c in cats]
    fig, ax1 = plt.subplots(figsize=(10, 4.4))
    y = range(len(cat_names))
    ax1.barh(list(y), cat_rev, color=NAVY, height=0.55, label="Net revenue")
    ax1.set_yticks(list(y))
    ax1.set_yticklabels(cat_names)
    ax1.invert_yaxis()
    ax1.xaxis.set_major_formatter(FuncFormatter(pkr_m))
    ax1.set_xlabel("Net revenue")
    ax1.set_title("Biggest revenue, lowest margin — the finding that changes the plan")
    ax1.grid(axis="x", color=LIGHT, lw=0.8)
    ax1.set_axisbelow(True)
    for sp in ("top", "right"):
        ax1.spines[sp].set_visible(False)
    ax2 = ax1.twiny()
    ax2.plot(cat_margin, list(y), color=RED, marker="D", ms=7, lw=0,
             label="Gross margin %")
    ax2.set_xlim(0, 45)
    ax2.set_xlabel("Gross margin %", color=RED)
    ax2.tick_params(axis="x", colors=RED)
    for sp in ("top", "right"):
        ax2.spines[sp].set_visible(False)
    for i, (r, mg) in enumerate(zip(cat_rev, cat_margin)):
        ax1.text(r + 90_000, i, f"PKR {r:,.0f}", va="center", fontsize=9)
        ax2.text(mg + 0.8, i, f"{mg:.1f}%", va="center", fontsize=9,
                 color=RED, fontweight="bold")
    ax1.text(0.98, 0.20,
             "Electronics: 58.4% of revenue at 18.1% margin —\n"
             "Clothing: 7.7% of revenue at 37.9% margin",
             transform=ax1.transAxes, ha="right", va="center",
             fontsize=9, color=RED, fontweight="bold",
             bbox=dict(boxstyle="round,pad=0.4", fc="#F4CCCC", ec="none"))
    fig.tight_layout()
    fig.savefig(OUT / "category_revenue_vs_margin.png", dpi=150)
    plt.close(fig)

    # ---- 3. channel share (stacked) + Online conversion (line) ----
    channels = ["Store", "Online", "WhatsApp"]
    ch_colors = {"Store": "#9DB8D2", "Online": TEAL, "WhatsApp": AMBER}
    shares = {ch: [next(c["share_pct"] for c in chan
                        if c["month"] == m["month"] and c["channel"] == ch)
                   for m in months] for ch in channels}
    online_conv = [next(c["conversion_pct"] for c in chan
                        if c["month"] == m["month"] and c["channel"] == "Online")
                   for m in months]
    fig, ax1 = plt.subplots(figsize=(10, 4.4))
    bottom = [0] * 12
    for ch in channels:
        ax1.bar(labels, shares[ch], bottom=bottom, color=ch_colors[ch],
                width=0.65, label=ch)
        bottom = [b + v for b, v in zip(bottom, shares[ch])]
    ax1.set_ylim(0, 100)
    ax1.set_ylabel("Share of net revenue %")
    ax1.set_title("Channel share and Online conversion (SAMPLE, 2026)")
    ax1.grid(axis="y", color=LIGHT, lw=0.8)
    ax1.set_axisbelow(True)
    for sp in ("top", "right"):
        ax1.spines[sp].set_visible(False)
    ax2 = ax1.twinx()
    ax2.plot(labels, online_conv, color=RED, marker="o", ms=4, lw=2,
             label="Online conversion %")
    ax2.set_ylabel("Online conversion %", color=RED)
    ax2.tick_params(axis="y", colors=RED)
    ax2.set_ylim(0, 6.5)
    for sp in ("top", "right"):
        ax2.spines[sp].set_visible(False)
    ax2.annotate("Jun: 1.8% — traffic peaked\n(444 sessions), orders did not",
                 xy=(5, online_conv[5]), xytext=(1.2, 5.6),
                 fontsize=9, color=RED, fontweight="bold",
                 arrowprops=dict(arrowstyle="->", color=RED, lw=1.2))
    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, frameon=False, loc="upper center",
               bbox_to_anchor=(0.5, -0.12), ncol=4)
    fig.tight_layout()
    fig.savefig(OUT / "channel_share_conversion.png", dpi=150)
    plt.close(fig)

    # ---- 4. top 5 products by ANNUAL revenue: first half vs second half ----
    # Annual top 5 (not H1 top 5): LED TV is the honest exception — it
    # FELL in H2 (the July stockout hit it), so the chart says so.
    top5_rows = conn.execute(
        """SELECT p.product_name,
                  ROUND(SUM(CASE WHEN f.returned = 0 AND f.month < '2026-07'
                                 THEN f.line_amount_pkr ELSE 0 END), 2) AS h1,
                  ROUND(SUM(CASE WHEN f.returned = 0 AND f.month >= '2026-07'
                                 THEN f.line_amount_pkr ELSE 0 END), 2) AS h2
           FROM fact_sales f
           JOIN dim_product p ON p.product_key = f.product_key
           GROUP BY p.product_name
           ORDER BY h1 + h2 DESC LIMIT 5""").fetchall()
    names = [r[0] for r in top5_rows]
    h1_vals = [r[1] for r in top5_rows]
    h2_vals = [r[2] for r in top5_rows]
    import numpy as np
    x = np.arange(len(names))
    w = 0.38
    fig, ax = plt.subplots(figsize=(10, 4.4))
    ax.bar(x - w / 2, h1_vals, w,
           color="#9DB8D2", label="First half (Jan–Jun)")
    ax.bar(x + w / 2, h2_vals, w,
           color=TEAL, label="Second half (Jul–Dec)")
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=12, ha="right")
    ax.yaxis.set_major_formatter(FuncFormatter(pkr_m))
    ax.set_ylabel("Net revenue")
    ax.set_ylim(0, max(h1_vals + h2_vals) * 1.12)
    ax.set_title("Top 5 products by annual revenue — H2 vs H1")
    ax.grid(axis="y", color=LIGHT, lw=0.8)
    ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.annotate("LED TV is the exception:\nit fell in H2 — the July\nstockout hit it hardest",
                xy=(names.index("LED TV 43in") + w / 2,
                    h2_vals[names.index("LED TV 43in")]),
                xytext=(names.index("LED TV 43in") + 0.4,
                        max(h1_vals + h2_vals) * 0.82),
                fontsize=9, color=RED, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color=RED, lw=1.2))
    ax.legend(frameon=False, loc="upper center",
              bbox_to_anchor=(0.5, -0.16), ncol=2)
    fig.tight_layout()
    fig.savefig(OUT / "top5_before_after.png", dpi=150)
    plt.close(fig)
    conn.close()

    for name in ("monthly_revenue_trend.png", "category_revenue_vs_margin.png",
                 "channel_share_conversion.png", "top5_before_after.png"):
        print(f"wrote {name}")


if __name__ == "__main__":
    main()
