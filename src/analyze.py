"""P32 — headline numbers + the story for the pack, recomputed from the DB.

Reads monthly_kpi / monthly_targets / monthly_prior_year /
category_monthly / channel_monthly and writes outputs/summary.json —
the single source the workbook, the PDF and the README quote.
Nothing here is typed: every number comes from a query, and the
story sentences are built from those numbers, so a wrong number
shows up in the words as well as the tables.

The story structure: Situation → Complication → Turning point →
Resolution → 3 decisions. Each claim is a computed fact:
  * the dip month = the largest month-on-month revenue fall;
  * the recovery driver = the channel with the largest H2−H1
    revenue growth, and the category with the largest H2−H1 growth;
  * the counter-intuitive finding = the top-revenue category's
    margin vs the top-margin category's revenue share;
  * the busiest month's margin vs the quietest month's margin.

Usage:  python3 src/analyze.py
"""
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "processed" / "sutlej.db"
OUT = ROOT / "outputs" / "summary.json"

MONTH_NAMES = {"01": "January", "02": "February", "03": "March",
               "04": "April", "05": "May", "06": "June", "07": "July",
               "08": "August", "09": "September", "10": "October",
               "11": "November", "12": "December"}


def mname(yyyymm):
    return f"{MONTH_NAMES[yyyymm[5:]]} {yyyymm[:4]}"


def money(n):
    return f"PKR {n:,.0f}"


def main():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    kpi = [dict(r) for r in conn.execute(
        "SELECT * FROM monthly_kpi ORDER BY month")]
    targets = {r["month"]: dict(r) for r in conn.execute(
        "SELECT * FROM monthly_targets")}
    prior = {r["month"]: dict(r) for r in conn.execute(
        "SELECT * FROM monthly_prior_year")}
    growth = {r["month"]: dict(r) for r in conn.execute(
        open(ROOT / "sql" / "02_growth.sql").read())}
    var = {r["month"]: dict(r) for r in conn.execute(
        open(ROOT / "sql" / "03_target_variance.sql").read())}
    cats = [dict(r) for r in conn.execute(
        open(ROOT / "sql" / "04_category_mix.sql").read()
        .split("-- annual mix")[1])]
    for c in cats:
        # Exact margin from the unrounded profit/revenue: the 2dp
        # a 2dp margin can round the wrong way at 1dp — narrative text
        # must use the exact margin, matching the
        # workbook's live formulas, not the 2dp rounding.
        c["margin_pct_exact"] = (100.0 * c["gross_profit_pkr"]
                                 / c["net_revenue_pkr"])
    chan = [dict(r) for r in conn.execute(
        "SELECT * FROM channel_monthly ORDER BY month, net_revenue_pkr DESC")]
    months = [k["month"] for k in kpi]
    first_month, last_month = months[0], months[-1]
    split_month = months[len(months) // 2]  # first month of second half
    # top-5 products, first half vs second half
    top5 = {}
    for half, cond in (("H1", f"month < '{split_month}'"), ("H2", f"month >= '{split_month}'")):
        top5[half] = [dict(r) for r in conn.execute(
            f"""SELECT p.product_name, p.category,
                       ROUND(SUM(CASE WHEN f.returned = 0
                                      THEN f.line_amount_pkr ELSE 0 END), 2)
                           AS net_revenue_pkr,
                       COUNT(*) AS sale_lines
                FROM fact_sales f
                JOIN dim_product p ON p.product_key = f.product_key
                WHERE {cond}
                GROUP BY p.product_name, p.category
                ORDER BY net_revenue_pkr DESC LIMIT 5""")]
    # H1 vs H2 by channel and by category
    halves = {}
    for half, cond in (("H1", f"month < '{split_month}'"), ("H2", f"month >= '{split_month}'")):
        halves[half] = {
            "revenue": conn.execute(
                f"SELECT SUM(net_revenue_pkr) FROM monthly_kpi WHERE {cond}"
            ).fetchone()[0],
            "orders": conn.execute(
                f"SELECT SUM(orders) FROM monthly_kpi WHERE {cond}"
            ).fetchone()[0],
            "channels": [dict(r) for r in conn.execute(
                f"""SELECT channel, SUM(orders) AS orders,
                           ROUND(SUM(net_revenue_pkr), 2) AS net_revenue_pkr,
                           ROUND(100.0 * SUM(net_revenue_pkr)
                                 / (SELECT SUM(net_revenue_pkr)
                                    FROM monthly_kpi WHERE {cond}), 2)
                               AS share_pct,
                           SUM(sessions) AS sessions,
                           ROUND(100.0 * SUM(orders)
                                 / NULLIF(SUM(sessions), 0), 2)
                               AS conversion_pct
                    FROM channel_monthly WHERE {cond}
                    GROUP BY channel ORDER BY net_revenue_pkr DESC""")],
            "categories": [dict(r) for r in conn.execute(
                f"""SELECT category, ROUND(SUM(net_revenue_pkr), 2)
                           AS net_revenue_pkr,
                           ROUND(SUM(gross_profit_pkr), 2) AS gross_profit_pkr
                    FROM category_monthly WHERE {cond}
                    GROUP BY category ORDER BY net_revenue_pkr DESC""")],
        }
    # Last month's returns: which category accounts for most of them?
    last_ret = conn.execute(
        """SELECT p.category, COUNT(*) AS lines,
                  ROUND(SUM(f.line_amount_pkr), 2) AS amount
           FROM fact_sales f
           JOIN dim_product p ON p.product_key = f.product_key
           WHERE f.month = ? AND f.returned = 1
           GROUP BY p.category ORDER BY amount DESC LIMIT 1""",
        (last_month,)).fetchone()
    last_returns_top = (dict(last_ret) if last_ret else
                        {"category": None, "lines": 0, "amount": 0})
    conn.close()

    by_month = {k["month"]: k for k in kpi}
    last_target_gap = round(
        by_month[last_month]["net_revenue_pkr"]
        - targets[last_month]["revenue_target_pkr"], 2)
    annual_revenue = round(sum(k["net_revenue_pkr"] for k in kpi), 2)
    annual_orders = sum(k["orders"] for k in kpi)
    annual_profit = round(sum(k["gross_profit_pkr"] for k in kpi), 2)
    annual_margin = round(100 * annual_profit / annual_revenue, 2)
    annual_returns = round(sum(k["returns_pkr"] for k in kpi), 2)
    annual_gross = round(sum(k["gross_sales_pkr"] for k in kpi), 2)
    annual_new = sum(k["new_customers"] for k in kpi)
    best = max(kpi, key=lambda k: k["net_revenue_pkr"])
    worst = min(kpi, key=lambda k: k["net_revenue_pkr"])
    worst_margin = min(kpi, key=lambda k: k["gross_margin_pct"])
    best_margin = max(kpi, key=lambda k: k["gross_margin_pct"])
    top_cat = cats[0]
    top_margin_cat = max(cats, key=lambda c: c["margin_pct_exact"])
    dip = min((g for g in growth.values() if g["revenue_mom_pct"] is not None),
              key=lambda g: g["revenue_mom_pct"])
    dip_month = dip["month"]
    dip_i = months.index(dip_month)
    dip_prev = by_month[months[dip_i - 1]] if dip_i else by_month[dip_month]
    after_dip = by_month[months[min(dip_i + 1, len(months) - 1)]]
    turn_month = months[min(dip_i + 2, len(months) - 1)]
    turn = by_month[turn_month]
    fewest = min(kpi, key=lambda k: k["orders"])

    chan_by = {(c["month"], c["channel"]): c for c in chan}
    def chan_at(month, name):
        return chan_by.get((month, name),
                           {"month": month, "channel": name, "orders": 0,
                            "net_revenue_pkr": 0, "share_pct": 0,
                            "sessions": 0, "conversion_pct": None})
    # recovery driver: channel with the largest H2 - H1 revenue growth,
    # over every channel present in either half (never a fixed list)
    def chan_h(half, name):
        return next((c for c in halves[half]["channels"]
                     if c["channel"] == name),
                    {"channel": name, "orders": 0, "net_revenue_pkr": 0,
                     "share_pct": 0, "sessions": 0, "conversion_pct": None})
    all_channels = sorted({c["channel"] for half in halves.values()
                           for c in half["channels"]})
    driver = max(all_channels,
                 key=lambda ch: chan_h("H2", ch)["net_revenue_pkr"]
                 - chan_h("H1", ch)["net_revenue_pkr"])
    driver_growth = (chan_h("H2", driver)["net_revenue_pkr"]
                     - chan_h("H1", driver)["net_revenue_pkr"])
    driver_growth_pct = round(100 * driver_growth
                              / chan_h("H1", driver)["net_revenue_pkr"], 1) \
        if chan_h("H1", driver)["net_revenue_pkr"] else 0.0
    # dip channel: largest conversion fall into the dip month
    def conv_fall(ch):
        prev = chan_at(dip_prev["month"], ch)["conversion_pct"]
        cur = chan_at(dip_month, ch)["conversion_pct"]
        return (prev - cur) if prev is not None and cur is not None else -999
    dip_channel = max(all_channels, key=conv_fall)
    dip_chan = chan_at(dip_month, dip_channel)
    dip_chan_prev = chan_at(dip_prev["month"], dip_channel)
    turn_chan = chan_at(turn_month, driver)
    last_chan = chan_at(last_month, driver)
    # category drivers, over every category present in either half
    def cat_h(half, name):
        return next((c for c in halves[half]["categories"]
                     if c["category"] == name),
                    {"category": name, "net_revenue_pkr": 0,
                     "gross_profit_pkr": 0})
    all_cats = sorted({c["category"] for half in halves.values()
                       for c in half["categories"]})
    def cat_growth(name):
        return (cat_h("H2", name)["net_revenue_pkr"]
                - cat_h("H1", name)["net_revenue_pkr"])
    cat_driver = max(all_cats, key=cat_growth)
    cat_driver_growth = cat_growth(cat_driver)
    # growth category to push: largest H2-H1 growth among categories
    # keeping more than the blended margin
    margin_by_cat = {c["category"]: c["margin_pct_exact"] for c in cats}
    push_candidates = [c for c in all_cats
                       if margin_by_cat.get(c, 0) > annual_margin] or all_cats
    growth_cat = max(push_candidates, key=cat_growth)
    growth_cat_growth = cat_growth(growth_cat)
    growth_cat_pct = round(100 * growth_cat_growth
                           / cat_h("H1", growth_cat)["net_revenue_pkr"], 1) \
        if cat_h("H1", growth_cat)["net_revenue_pkr"] else 0.0
    # channel whose share fell most H1 -> H2 (the other side of the shift)
    share_faller = min(all_channels,
                       key=lambda ch: chan_h("H2", ch)["share_pct"]
                       - chan_h("H1", ch)["share_pct"])
    h2_minus_h1 = halves["H2"]["revenue"] - halves["H1"]["revenue"]

    # ---- the story, built from the numbers ----
    def conv(c):
        return f"{c['conversion_pct']:.1f}%" if c.get("conversion_pct") is not None else "n/a"
    story = {
        "situation": (
            f"Sutlej Store opened {first_month[:4]} at "
            f"{money(by_month[first_month]['net_revenue_pkr'])} in "
            f"{mname(first_month).split()[0]}"
            + (f" — the year's weakest month" if worst["month"] == first_month else "")
            + f", and by {mname(dip_prev['month']).split()[0]} the shop was "
            f"doing {money(dip_prev['net_revenue_pkr'])} a month, "
            f"{dip_prev['orders']} orders, and the first half closed at "
            f"{money(halves['H1']['revenue'])} across "
            f"{halves['H1']['orders']} orders."),
        "complication": (
            f"Then {mname(dip_month).split()[0]} fell "
            f"{abs(dip['revenue_mom_pct']):.1f}% in one month — "
            f"{money(dip_prev['net_revenue_pkr'])} down to "
            f"{money(by_month[dip_month]['net_revenue_pkr'])} — and "
            f"{mname(after_dip['month']).split()[0]} "
            f"{'stayed down' if after_dip['net_revenue_pkr'] <= by_month[dip_month]['net_revenue_pkr'] * 1.05 else 'recovered only partly'} "
            f"at {money(after_dip['net_revenue_pkr'])} with "
            f"{after_dip['orders']} orders"
            + (" — the fewest of any month" if after_dip["month"] == fewest["month"] else "")
            + f". The fall shows in {dip_channel}: conversion "
            f"{conv(dip_chan)} on {dip_chan['sessions']} sessions, from "
            f"{conv(dip_chan_prev)} in {mname(dip_prev['month']).split()[0]}, "
            f"and {dip_channel} revenue fell to "
            f"{money(dip_chan['net_revenue_pkr'])} — "
            f"{dip_chan['share_pct']:.1f}% of the month, against "
            f"{dip_chan_prev['share_pct']:.1f}%."),
        "turning_point": (
            f"{mname(turn_month).split()[0]} is the turn: {driver} "
            f"conversion was {conv(turn_chan)}, the {growth_cat} push "
            f"started, and revenue moved "
            f"{growth[turn_month]['revenue_mom_pct']:+.1f}% in a month to "
            f"{money(turn['net_revenue_pkr'])}. From "
            f"{mname(turn_month).split()[0]} on, {driver} held its "
            f"second-half share — {chan_h('H2', driver)['share_pct']:.1f}% "
            f"of H2 revenue against {chan_h('H1', driver)['share_pct']:.1f}% in H1."),
        "resolution": (
            f"The second half closed at {money(halves['H2']['revenue'])} — "
            f"{money(abs(h2_minus_h1))} "
            f"{'more' if h2_minus_h1 >= 0 else 'less'} than the first half "
            f"({100 * h2_minus_h1 / halves['H1']['revenue']:+.1f}%) — "
            f"and {mname(best['month']).split()[0]} was the year's biggest "
            f"month at {money(best['net_revenue_pkr'])} with "
            f"{best['orders']} orders. The recovery was driven by "
            f"{driver}: {money(chan_h('H1', driver)['net_revenue_pkr'])} "
            f"in H1 to {money(chan_h('H2', driver)['net_revenue_pkr'])} "
            f"in H2 ({driver_growth_pct:+.1f}%), its share of revenue "
            f"rising from {chan_h('H1', driver)['share_pct']:.1f}% to "
            f"{chan_h('H2', driver)['share_pct']:.1f}%, with "
            f"{cat_driver} adding {money(cat_driver_growth)} on top. "
            f"The year ends at {money(annual_revenue)} across "
            f"{annual_orders} orders at {annual_margin:.1f}% gross margin."),
        "counter_intuitive": (
            f"The finding that changes the plan: {top_cat['category']} "
            f"is {top_cat['share_pct']:.1f}% of the year's revenue "
            f"({money(top_cat['net_revenue_pkr'])}) but keeps only "
            f"{top_cat['margin_pct_exact']:.1f}% of each rupee"
            + (" — the lowest margin of any category"
               if top_cat["margin_pct_exact"] == min(margin_by_cat.values()) else "")
            + f" — while {top_margin_cat['category']}, just "
            f"{top_margin_cat['share_pct']:.1f}% of revenue, keeps "
            f"{top_margin_cat['margin_pct_exact']:.1f}%. And the busiest "
            f"month is not the most profitable per rupee: "
            f"{mname(best['month']).split()[0]} ran at "
            f"{best['gross_margin_pct']:.1f}% margin, "
            f"{'below' if best['gross_margin_pct'] < by_month[first_month]['gross_margin_pct'] else 'against'} "
            f"{mname(first_month).split()[0]}'s "
            f"{by_month[first_month]['gross_margin_pct']:.1f}%."),
    }

    decisions = [
        {
            "decision": f"Put the next rupee of stock and ads behind "
                        f"{driver} and {growth_cat}.",
            "why": (f"{driver} grew {driver_growth_pct:+.1f}% from H1 to H2 "
                    f"({money(chan_h('H1', driver)['net_revenue_pkr'])} to "
                    f"{money(chan_h('H2', driver)['net_revenue_pkr'])}), "
                    f"and the categories that travelled with it grew too — "
                    f"{cat_driver} added {money(cat_driver_growth)} and "
                    f"{growth_cat} added {money(growth_cat_growth)} "
                    f"({growth_cat_pct:+.1f}%); "
                    f"{share_faller}'s share moved from "
                    f"{chan_h('H1', share_faller)['share_pct']:.1f}% to "
                    f"{chan_h('H2', share_faller)['share_pct']:.1f}% over the "
                    f"same period."),
            "action": f"Protect what {driver} depends on, hold {driver} "
                      f"conversion at its {mname(last_month).split()[0]} "
                      f"level ({conv(last_chan)}), and repeat the "
                      f"{growth_cat} push every quarter.",
        },
        {
            "decision": f"Never let one channel be a single point of "
                        f"failure again.",
            "why": (f"{mname(dip_month).split()[0]} cost "
                    f"{money(dip_prev['net_revenue_pkr'] - by_month[dip_month]['net_revenue_pkr'])} "
                    f"of revenue in a single month "
                    f"({dip['revenue_mom_pct']:.1f}%) while {dip_channel} "
                    f"conversion fell to {conv(dip_chan)} on "
                    f"{dip_chan['sessions']} sessions, and "
                    f"{mname(after_dip['month']).split()[0]} followed with "
                    f"{after_dip['orders']} orders."),
            "action": f"A backup route for {dip_channel} on standby, and "
                      f"a buffer of {top_cat['category']} stock ordered "
                      f"before {mname(dip_month).split()[0]} — the two "
                      f"months together cost roughly "
                      f"{money((dip_prev['net_revenue_pkr'] - by_month[dip_month]['net_revenue_pkr']) + max(dip_prev['net_revenue_pkr'] - after_dip['net_revenue_pkr'], 0))} "
                      f"against a normal "
                      f"{mname(dip_prev['month']).split()[0]}.",
        },
        {
            "decision": f"Sell more of what keeps the rupee — rebalance "
                        f"the mix toward {top_margin_cat['category']} and "
                        f"{growth_cat}.",
            "why": (f"{top_cat['category']} is {top_cat['share_pct']:.1f}% "
                    f"of revenue at {top_cat['margin_pct_exact']:.1f}% margin, "
                    f"while {top_margin_cat['category']} keeps "
                    f"{top_margin_cat['margin_pct_exact']:.1f}% on "
                    f"{money(top_margin_cat['net_revenue_pkr'])} of "
                    f"revenue; every PKR 100,000 shifted from "
                    f"{top_cat['category']} to {top_margin_cat['category']} "
                    f"earns about PKR "
                    f"{round(100_000 * (top_margin_cat['margin_pct_exact'] - top_cat['margin_pct_exact']) / 100):,} "
                    f"more profit."),
            "action": f"Give {top_margin_cat['category']} and {growth_cat} "
                      f"the front of the shop and the {driver} homepage "
                      f"in the next sale — and judge the next sale on "
                      f"margin, not just revenue.",
        },
    ]

    attention = [
        f"{mname(dip_month)}: revenue {dip['revenue_mom_pct']:+.1f}% MoM — "
        f"{dip_channel} conversion {conv(dip_chan)} on "
        f"{dip_chan['sessions']} sessions.",
        f"{mname(after_dip['month'])}: {after_dip['orders']} orders"
        + (" — the year's fewest" if after_dip["month"] == fewest["month"] else "")
        + f", revenue {money(after_dip['net_revenue_pkr'])}.",
        f"{mname(best['month']).split()[0]}: biggest month "
        f"({money(best['net_revenue_pkr'])}) at "
        f"{best['gross_margin_pct']:.1f}% margin, against "
        f"{mname(first_month).split()[0]}'s "
        f"{by_month[first_month]['gross_margin_pct']:.1f}%.",
        f"{mname(last_month).split()[0]} "
        f"{'missed' if last_target_gap < 0 else 'beat'} its revenue "
        f"target by {money(abs(last_target_gap))} "
        f"({money(by_month[last_month]['net_revenue_pkr'])} vs "
        f"{money(targets[last_month]['revenue_target_pkr'])}).",
        f"{mname(last_month).split()[0]} returns ran at "
        f"{by_month[last_month]['returns_rate_pct']:.1f}% — "
        f"{by_month[last_month]['returned_lines']} lines"
        + (f", {money(last_returns_top['amount'])} of the "
           f"{money(by_month[last_month]['returns_pkr'])} from "
           f"{last_returns_top['category']}."
           if last_returns_top["category"] else "."),
        f"Lowest-margin month: {mname(worst_margin['month'])} at "
        f"{worst_margin['gross_margin_pct']:.1f}% margin.",
        f"Returns ran at {round(100 * annual_returns / annual_gross, 1)}% "
        f"of gross sales for the year ({money(annual_returns)} of "
        f"{money(annual_gross)}).",
        f"Repeat rate reached {by_month[last_month]['repeat_rate_pct']:.0f}% "
        f"in {mname(last_month).split()[0]}, from "
        f"{by_month[first_month]['repeat_rate_pct']:.0f}% in "
        f"{mname(first_month).split()[0]}.",
    ]

    summary = {
        "project": "P32 — Data Visualisation Storytelling Pack",
        "client_sample": "Sutlej Store — fictional general store, Multan (SAMPLE data)",
        "period": f"{mname(first_month)}–{mname(last_month)}",
        "generated_from": "data/processed/sutlej.db (seed 32, deterministic)",
        "annual": {
            "net_revenue_pkr": annual_revenue,
            "gross_sales_pkr": annual_gross,
            "returns_pkr": annual_returns,
            "returns_rate_pct": round(100 * annual_returns / annual_gross, 2),
            "gross_profit_pkr": annual_profit,
            "gross_margin_pct": annual_margin,
            "orders": annual_orders,
            "avg_order_value_pkr": round(annual_revenue / annual_orders, 2),
            "new_customers": annual_new,
            "sale_lines": sum(k["sale_lines"] for k in kpi),
            "returned_lines": sum(k["returned_lines"] for k in kpi),
        },
        "best_month": {"month": best["month"], "name": mname(best["month"]),
                       "net_revenue_pkr": best["net_revenue_pkr"],
                       "gross_margin_pct": best["gross_margin_pct"],
                       "orders": best["orders"]},
        "worst_month": {"month": worst["month"], "name": mname(worst["month"]),
                        "net_revenue_pkr": worst["net_revenue_pkr"],
                        "gross_margin_pct": worst["gross_margin_pct"],
                        "orders": worst["orders"]},
        "worst_margin_month": {"month": worst_margin["month"],
                               "name": mname(worst_margin["month"]),
                               "gross_margin_pct": worst_margin["gross_margin_pct"]},
        "dip": {"month": dip_month, "name": mname(dip_month),
                "revenue_mom_pct": dip["revenue_mom_pct"],
                "net_revenue_pkr": by_month[dip_month]["net_revenue_pkr"],
                "prev_month_revenue_pkr": dip_prev["net_revenue_pkr"],
                "channel": dip_channel,
                "channel_sessions": dip_chan["sessions"],
                "channel_conversion_pct": dip_chan["conversion_pct"],
                "channel_conversion_prev_pct": dip_chan_prev["conversion_pct"],
                "channel_orders": dip_chan["orders"]},
        "after_dip": {"month": after_dip["month"],
                      "name": mname(after_dip["month"]),
                      "orders": after_dip["orders"],
                      "net_revenue_pkr": after_dip["net_revenue_pkr"]},
        "turning_point": {"month": turn_month, "name": mname(turn_month)},
        "recovery_driver": {"channel": driver,
                            "h1_revenue_pkr": chan_h("H1", driver)["net_revenue_pkr"],
                            "h2_revenue_pkr": chan_h("H2", driver)["net_revenue_pkr"],
                            "growth_pkr": driver_growth,
                            "growth_pct": driver_growth_pct,
                            "h1_share_pct": chan_h("H1", driver)["share_pct"],
                            "h2_share_pct": chan_h("H2", driver)["share_pct"],
                            "category": cat_driver,
                            "category_growth_pkr": cat_driver_growth,
                            "growth_category": growth_cat,
                            "growth_category_growth_pkr": growth_cat_growth,
                            "growth_category_growth_pct": growth_cat_pct},
        "halves": {
            "H1": {"revenue_pkr": halves["H1"]["revenue"],
                   "orders": halves["H1"]["orders"],
                   "channels": halves["H1"]["channels"],
                   "categories": halves["H1"]["categories"]},
            "H2": {"revenue_pkr": halves["H2"]["revenue"],
                   "orders": halves["H2"]["orders"],
                   "channels": halves["H2"]["channels"],
                   "categories": halves["H2"]["categories"]},
        },
        "counter_intuitive": {
            "top_revenue_category": top_cat["category"],
            "top_revenue_share_pct": top_cat["share_pct"],
            "top_revenue_margin_pct": top_cat["margin_pct"],
            "top_revenue_pkr": top_cat["net_revenue_pkr"],
            "top_margin_category": top_margin_cat["category"],
            "top_margin_margin_pct": top_margin_cat["margin_pct"],
            "top_margin_share_pct": top_margin_cat["share_pct"],
            "top_margin_pkr": top_margin_cat["net_revenue_pkr"],
        },
        "category_mix_annual": [{k: v for k, v in c.items()
                                if k != "margin_pct_exact"} for c in cats],
        "top5_products": top5,
        "monthly": [
            {**{k: kk[k] for k in
                ("month", "orders", "net_revenue_pkr", "gross_sales_pkr",
                 "returns_pkr", "gross_profit_pkr", "gross_margin_pct",
                 "returns_rate_pct", "avg_order_value_pkr", "new_customers",
                 "repeat_customers", "repeat_rate_pct")},
             "revenue_target_pkr": targets[kk["month"]]["revenue_target_pkr"],
             "revenue_variance_pct": var[kk["month"]]["revenue_variance_pct"],
             "revenue_rag": var[kk["month"]]["revenue_rag"],
             "revenue_mom_pct": growth[kk["month"]]["revenue_mom_pct"],
             "revenue_yoy_pct": growth[kk["month"]]["revenue_yoy_pct"]}
            for kk in kpi],
        "channels_monthly": chan,
        "story": story,
        "decisions": decisions,
        "attention": attention,
        "narrative": [story["situation"], story["complication"],
                      story["turning_point"], story["resolution"],
                      story["counter_intuitive"]],
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"annual net revenue {money(annual_revenue)} | "
          f"{annual_orders} orders | margin {annual_margin}%")
    print(f"dip {mname(dip_month)} {dip['revenue_mom_pct']:+.1f}% MoM | "
          f"best {mname(best['month'])} {money(best['net_revenue_pkr'])} | "
          f"worst {mname(worst['month'])} {money(worst['net_revenue_pkr'])}")
    print(f"recovery driver {driver} {driver_growth_pct:+.1f}% "
          f"(H1 {money(chan_h('H1', driver)['net_revenue_pkr'])} -> "
          f"H2 {money(chan_h('H2', driver)['net_revenue_pkr'])})")
    print(f"counter-intuitive: {top_cat['category']} "
          f"{top_cat['share_pct']:.1f}% of revenue at "
          f"{top_cat['margin_pct_exact']:.1f}% margin; "
          f"{top_margin_cat['category']} {top_margin_cat['margin_pct_exact']:.1f}% margin")
    print(f"wrote {OUT.name}")


if __name__ == "__main__":
    main()
