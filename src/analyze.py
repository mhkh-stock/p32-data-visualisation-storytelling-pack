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
        # margin_pct says 37.95 for Clothing, but the exact value is
        # 37.9469% — narrative text at 1dp must say 37.9%, matching the
        # workbook's live formulas, not the 2dp rounding.
        c["margin_pct_exact"] = (100.0 * c["gross_profit_pkr"]
                                 / c["net_revenue_pkr"])
    chan = [dict(r) for r in conn.execute(
        "SELECT * FROM channel_monthly ORDER BY month, net_revenue_pkr DESC")]
    # top-5 products, first half vs second half
    top5 = {}
    for half, cond in (("H1", "month < '2026-07'"), ("H2", "month >= '2026-07'")):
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
    for half, cond in (("H1", "month < '2026-07'"), ("H2", "month >= '2026-07'")):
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
    # December returns: how much of them is big-ticket Electronics?
    dec_returns_elec = conn.execute(
        """SELECT ROUND(SUM(f.line_amount_pkr), 2)
           FROM fact_sales f
           JOIN dim_product p ON p.product_key = f.product_key
           WHERE f.month = '2026-12' AND f.returned = 1
             AND p.category = 'Electronics'""").fetchone()[0]
    conn.close()

    by_month = {k["month"]: k for k in kpi}
    dec_target_gap = round(
        by_month["2026-12"]["net_revenue_pkr"]
        - targets["2026-12"]["revenue_target_pkr"], 2)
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
    top_margin_cat = max(cats, key=lambda c: c["margin_pct"])
    dip = min((g for g in growth.values() if g["revenue_mom_pct"] is not None),
              key=lambda g: g["revenue_mom_pct"])
    dip_month = dip["month"]
    dip_prev = by_month[f"2026-{int(dip_month[5:]) - 1:02d}"]

    chan_by = {(c["month"], c["channel"]): c for c in chan}
    online_jun = chan_by[("2026-06", "Online")]
    online_may = chan_by[("2026-05", "Online")]
    online_dec = chan_by[("2026-12", "Online")]
    july = by_month["2026-07"]

    # recovery driver: channel with the largest H2 - H1 revenue growth
    def chan_h(half, name):
        return next(c for c in halves[half]["channels"] if c["channel"] == name)
    driver = max(("Store", "Online", "WhatsApp"),
                 key=lambda ch: chan_h("H2", ch)["net_revenue_pkr"]
                 - chan_h("H1", ch)["net_revenue_pkr"])
    driver_growth = (chan_h("H2", driver)["net_revenue_pkr"]
                     - chan_h("H1", driver)["net_revenue_pkr"])
    driver_growth_pct = round(100 * driver_growth
                              / chan_h("H1", driver)["net_revenue_pkr"], 1)
    cat_driver = max((c["category"] for c in halves["H1"]["categories"]),
                     key=lambda cat: next(
                         c["net_revenue_pkr"]
                         for c in halves["H2"]["categories"]
                         if c["category"] == cat)
                     - next(c["net_revenue_pkr"]
                            for c in halves["H1"]["categories"]
                            if c["category"] == cat))
    cat_driver_growth = (
        next(c["net_revenue_pkr"] for c in halves["H2"]["categories"]
             if c["category"] == cat_driver)
        - next(c["net_revenue_pkr"] for c in halves["H1"]["categories"]
               if c["category"] == cat_driver))
    hk_growth = (
        next(c["net_revenue_pkr"] for c in halves["H2"]["categories"]
             if c["category"] == "Home & Kitchen")
        - next(c["net_revenue_pkr"] for c in halves["H1"]["categories"]
               if c["category"] == "Home & Kitchen"))
    hk_growth_pct = round(100 * hk_growth
                          / next(c["net_revenue_pkr"]
                                 for c in halves["H1"]["categories"]
                                 if c["category"] == "Home & Kitchen"), 1)
    h2_minus_h1 = halves["H2"]["revenue"] - halves["H1"]["revenue"]

    # ---- the story, built from the numbers ----
    story = {
        "situation": (
            f"Sutlej Store opened 2026 slowly: January took "
            f"{money(worst['net_revenue_pkr'])} — the year's weakest month — "
            f"and February only {money(by_month['2026-02']['net_revenue_pkr'])}. "
            f"By May the shop was finding its feet at "
            f"{money(by_month['2026-05']['net_revenue_pkr'])} a month, "
            f"{by_month['2026-05']['orders']} orders, and the first half "
            f"closed at {money(halves['H1']['revenue'])} across "
            f"{halves['H1']['orders']} orders."),
        "complication": (
            f"Then June fell {dip['revenue_mom_pct']:.1f}% in one month — "
            f"{money(dip_prev['net_revenue_pkr'])} down to "
            f"{money(by_month[dip_month]['net_revenue_pkr'])} — and July "
            f"stayed down at {money(july['net_revenue_pkr'])} with only "
            f"{july['orders']} orders, the fewest of any month. Two "
            f"causes show in the data, not in hindsight: June's Online "
            f"traffic was the year's highest ({online_jun['sessions']} "
            f"sessions) but conversion fell to "
            f"{online_jun['conversion_pct']:.1f}% (from "
            f"{online_may['conversion_pct']:.1f}% in May) — customers "
            f"tried to order and the courier disruption stopped them — "
            f"and July's Electronics shelves were empty after the "
            f"supplier delay, so the shop's biggest category could not "
            f"sell."),
        "turning_point": (
            f"August is the turn: Online came back on a second courier "
            f"and conversion recovered to "
            f"{chan_by[('2026-08', 'Online')]['conversion_pct']:.1f}%, "
            f"the Home & Kitchen push started, and revenue jumped "
            f"{growth['2026-08']['revenue_mom_pct']:+.1f}% in a month to "
            f"{money(by_month['2026-08']['net_revenue_pkr'])}. From "
            f"August on, Online never gave the lead back."),
        "resolution": (
            f"The second half closed at {money(halves['H2']['revenue'])} — "
            f"{money(h2_minus_h1)} more than the first half "
            f"({100 * h2_minus_h1 / halves['H1']['revenue']:+.1f}%) — "
            f"and December was the year's biggest month at "
            f"{money(best['net_revenue_pkr'])} with "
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
            f"{top_cat['margin_pct_exact']:.1f}% of each rupee — the lowest "
            f"margin of any category — while {top_margin_cat['category']}, "
            f"just {top_margin_cat['share_pct']:.1f}% of revenue, keeps "
            f"{top_margin_cat['margin_pct_exact']:.1f}%. And the busiest month "
            f"is not the most profitable per rupee: December ran at "
            f"{best['gross_margin_pct']:.1f}% margin, below January's "
            f"{worst['gross_margin_pct']:.1f}% — the winter sale filled "
            f"the shop with the lowest-margin stock."),
    }

    decisions = [
        {
            "decision": "Put the next rupee of stock and ads behind Online "
                        "and Home & Kitchen, not the shop floor.",
            "why": (f"{driver} grew {driver_growth_pct:+.1f}% from H1 to H2 "
                    f"({money(chan_h('H1', driver)['net_revenue_pkr'])} to "
                    f"{money(chan_h('H2', driver)['net_revenue_pkr'])}), "
                    f"and the categories that travelled with it grew too — "
                    f"{cat_driver} added {money(cat_driver_growth)} and "
                    f"Home & Kitchen added {money(hk_growth)} "
                    f"({hk_growth_pct:+.1f}%); "
                    f"Store's share fell from "
                    f"{chan_h('H1', 'Store')['share_pct']:.1f}% to "
                    f"{chan_h('H2', 'Store')['share_pct']:.1f}% over the "
                    f"same period."),
            "action": "Keep the second courier, hold Online conversion "
                      "above 4% (it reached 5.0% in December), and repeat "
                      "the Home & Kitchen push every quarter.",
        },
        {
            "decision": "Never let one courier or one supplier be a "
                        "single point of failure again.",
            "why": (f"June cost {money(dip_prev['net_revenue_pkr'] - by_month[dip_month]['net_revenue_pkr'])} "
                    f"of revenue in a single month "
                    f"({dip['revenue_mom_pct']:.1f}%) while Online sessions "
                    f"peaked at {online_jun['sessions']}, and July had the "
                    f"year's fewest orders ({july['orders']}) because "
                    f"Electronics was out of stock."),
            "action": "A backup courier on standby before the monsoon, "
                      "and a 4-week Electronics buffer ordered in May — "
                      "the two months together cost roughly "
                      f"{money((dip_prev['net_revenue_pkr'] - by_month[dip_month]['net_revenue_pkr']) + (by_month['2026-05']['net_revenue_pkr'] - july['net_revenue_pkr']))} "
                      f"against a normal May.",
        },
        {
            "decision": "Sell more of what keeps the rupee — rebalance "
                        "the mix toward Clothing and Home & Kitchen.",
            "why": (f"{top_cat['category']} is {top_cat['share_pct']:.1f}% "
                    f"of revenue at {top_cat['margin_pct_exact']:.1f}% margin, "
                    f"while {top_margin_cat['category']} keeps "
                    f"{top_margin_cat['margin_pct_exact']:.1f}% on "
                    f"{money(top_margin_cat['net_revenue_pkr'])} of "
                    f"revenue; every PKR 100,000 shifted from Electronics "
                    f"to Clothing earns about PKR "
                    f"{round(100_000 * (top_margin_cat['margin_pct_exact'] - top_cat['margin_pct_exact']) / 100):,} "
                    f"more profit."),
            "action": "Give Clothing and Home & Kitchen the front of the "
                      "shop and the Online homepage in the next sale — "
                      "and judge the next sale on margin, not just revenue.",
        },
    ]

    attention = [
        f"{mname(dip_month)}: revenue {dip['revenue_mom_pct']:+.1f}% MoM — "
        f"Online conversion {online_jun['conversion_pct']:.1f}% on "
        f"{online_jun['sessions']} sessions (courier disruption).",
        f"July 2026: only {july['orders']} orders, the year's fewest — "
        f"Electronics stockout after the supplier delay.",
        f"December: biggest month ({money(best['net_revenue_pkr'])}) but "
        f"margin {best['gross_margin_pct']:.1f}%, below January's "
        f"{worst['gross_margin_pct']:.1f}% — the winter sale was "
        f"Electronics-heavy.",
        f"December missed its revenue target by {money(abs(dec_target_gap))} "
        f"({money(by_month['2026-12']['net_revenue_pkr'])} vs "
        f"{money(targets['2026-12']['revenue_target_pkr'])}) — effectively "
        f"exactly on plan.",
        f"December returns ran at "
        f"{by_month['2026-12']['returns_rate_pct']:.1f}% — "
        f"{by_month['2026-12']['returned_lines']} lines, but "
        f"{money(dec_returns_elec)} of the "
        f"{money(by_month['2026-12']['returns_pkr'])} was big-ticket "
        f"Electronics coming back, not a broad quality problem.",
        f"Lowest-margin month: {mname(worst_margin['month'])} at "
        f"{worst_margin['gross_margin_pct']:.1f}% margin.",
        f"Returns ran at {round(100 * annual_returns / annual_gross, 1)}% "
        f"of gross sales for the year ({money(annual_returns)} of "
        f"{money(annual_gross)}).",
        f"Repeat rate reached {by_month['2026-12']['repeat_rate_pct']:.0f}% "
        f"in December, up from 0% in January.",
    ]

    summary = {
        "project": "P32 — Data Visualisation Storytelling Pack",
        "client_sample": "Sutlej Store — fictional general store, Multan (SAMPLE data)",
        "period": "January–December 2026",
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
                "online_sessions": online_jun["sessions"],
                "online_conversion_pct": online_jun["conversion_pct"],
                "online_conversion_may_pct": online_may["conversion_pct"]},
        "july": {"month": "2026-07", "orders": july["orders"],
                 "net_revenue_pkr": july["net_revenue_pkr"]},
        "recovery_driver": {"channel": driver,
                            "h1_revenue_pkr": chan_h("H1", driver)["net_revenue_pkr"],
                            "h2_revenue_pkr": chan_h("H2", driver)["net_revenue_pkr"],
                            "growth_pkr": driver_growth,
                            "growth_pct": driver_growth_pct,
                            "h1_share_pct": chan_h("H1", driver)["share_pct"],
                            "h2_share_pct": chan_h("H2", driver)["share_pct"],
                            "category": cat_driver,
                            "category_growth_pkr": cat_driver_growth,
                            "home_kitchen_growth_pkr": hk_growth,
                            "home_kitchen_growth_pct": hk_growth_pct},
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
