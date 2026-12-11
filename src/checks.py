"""P32 — verification suite: proves the pack, never trusts it.

Recomputes everything independently — from the raw CSVs in Python,
not from the database — and compares it with the database, the
workbook (recalculated in LibreOffice), the report PDF, the
summary.json and the README. A mistake in any one shows up as a
failure. Includes an independent re-implementation of the monthly
KPIs, the RAG rules, the channel conversion and the STORY rules
(dip month, recovery driver, counter-intuitive finding) that must
reproduce the database row for row.

Usage:  python3 src/checks.py   (exit 0 = all passing)
"""
import csv
import hashlib
import json
import shutil
import sqlite3
import subprocess
import sys
from datetime import date
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "processed" / "sutlej.db"
XLSX = ROOT / "outputs" / "storytelling_dashboard_SAMPLE.xlsx"
PDF = ROOT / "outputs" / "storytelling_pack_SAMPLE.pdf"
SUMMARY = ROOT / "outputs" / "summary.json"

CHECKS = 0
FAILURES = []


def check(name, ok, detail=""):
    global CHECKS
    CHECKS += 1
    if not ok:
        FAILURES.append(f"{name}  ({detail})")
    print(f"{'PASS' if ok else 'FAIL'}  {name}"
          + (f"  ({detail})" if detail and not ok else ""))


def close(a, b, tol=0.01):
    return a is not None and b is not None and abs(a - b) <= tol


def rag_revenue(actual, target):
    if actual >= target:
        return "GREEN"
    if actual >= 0.95 * target:
        return "AMBER"
    return "RED"


def rag_margin(actual_pct, target_pct):
    if actual_pct >= target_pct:
        return "GREEN"
    if actual_pct >= target_pct - 2.0:
        return "AMBER"
    return "RED"


def rag_returns(actual_pct, target_pct):
    if actual_pct <= target_pct:
        return "GREEN"
    if actual_pct <= target_pct + 1.0:
        return "AMBER"
    return "RED"


def rag_new(actual, target):
    if actual >= target:
        return "GREEN"
    if actual >= 0.80 * target:
        return "AMBER"
    return "RED"


def read_csv(name):
    with open(ROOT / "data" / "raw" / name, newline="") as f:
        return list(csv.DictReader(f))


def main():
    # ================= 1. Files exist =================
    expected = [
        "README.md", "PACKAGE-NOTE.md", "requirements.txt", ".gitignore",
        "data/README.md", "data/schema.sql",
        "data/raw/daily_sales.csv", "data/raw/monthly_targets.csv",
        "data/raw/monthly_prior_year.csv", "data/raw/monthly_channels.csv",
        "data/raw/data_manifest.json",
        "data/processed/sutlej.db",
        "sql/01_monthly_kpi.sql", "sql/02_growth.sql",
        "sql/03_target_variance.sql", "sql/04_category_mix.sql",
        "sql/05_channel_story.sql",
        "powerbi/model.md", "powerbi/dax_measures.md",
        "powerbi/build_guide.md",
        "src/generate_data.py", "src/load_data.py", "src/analyze.py",
        "src/build_charts.py", "src/build_workbook.py",
        "src/build_report.py", "src/checks.py",
        "outputs/summary.json", "outputs/storytelling_dashboard_SAMPLE.xlsx",
        "outputs/storytelling_pack_SAMPLE.pdf",
        "outputs/monthly_revenue_trend.png",
        "outputs/category_revenue_vs_margin.png",
        "outputs/channel_share_conversion.png",
        "outputs/top5_before_after.png",
    ]
    for f in expected:
        check(f"file exists: {f}", (ROOT / f).exists())
    missing = [f for f in expected if not (ROOT / f).exists()]
    if missing:
        print(f"\n{CHECKS - len(FAILURES)}/{CHECKS} checks passed")
        print(f"{len(FAILURES)} FAILURES:")
        for f in FAILURES:
            print(f"  - {f}")
        print("Cannot continue: missing file(s) above — rebuild first "
              "(see README Reproduce).")
        return 1

    # ================= 2. Raw CSVs =================
    sales = read_csv("daily_sales.csv")
    targets = read_csv("monthly_targets.csv")
    prior = read_csv("monthly_prior_year.csv")
    chan_csv = read_csv("monthly_channels.csv")
    manifest = json.loads((ROOT / "data" / "raw" / "data_manifest.json").read_text())

    check("daily_sales: 655 lines", len(sales) == 655, f"got {len(sales)}")
    check("daily_sales: header is the 13 expected columns",
          list(sales[0]) == ["order_id", "sale_date", "customer_id",
                             "customer_type", "channel", "product",
                             "category", "qty", "unit_price_pkr",
                             "unit_cost_pkr", "line_amount_pkr", "returned"])
    months = sorted({r["sale_date"][:7] for r in sales})
    check("daily_sales: all 12 months of 2026 present",
          months == [f"2026-{m:02d}" for m in range(1, 13)], str(months))
    bad_dates = [r for r in sales
                 if not (len(r["sale_date"]) == 10
                         and r["sale_date"][4] == "-")]
    check("daily_sales: all sale_dates are ISO YYYY-MM-DD", not bad_dates,
          f"{len(bad_dates)} bad")
    try:
        for r in sales:
            date.fromisoformat(r["sale_date"])
        dates_ok = True
    except ValueError:
        dates_ok = False
    check("daily_sales: all sale_dates are real calendar dates", dates_ok)
    key_nulls = [r for r in sales if not all(
        r[c] for c in ("order_id", "sale_date", "customer_id", "product",
                       "category", "qty", "unit_price_pkr",
                       "line_amount_pkr"))]
    check("daily_sales: no nulls in key fields", not key_nulls,
          f"{len(key_nulls)} rows")
    bad_amount = [r for r in sales
                  if abs(float(r["line_amount_pkr"])
                         - int(r["qty"]) * float(r["unit_price_pkr"])) > 0.01]
    check("daily_sales: every line_amount = qty x unit_price",
          not bad_amount, f"{len(bad_amount)} mismatches")
    bad_cost = [r for r in sales
                if float(r["unit_cost_pkr"]) >= float(r["unit_price_pkr"])]
    check("daily_sales: unit_cost < unit_price on every line",
          not bad_cost, f"{len(bad_cost)} violations")
    check("daily_sales: returned is 0 or 1 only",
          {r["returned"] for r in sales} <= {"0", "1"})
    check("daily_sales: customer_type is new or repeat only",
          {r["customer_type"] for r in sales} <= {"new", "repeat"})
    check("daily_sales: channel is Store/Online/WhatsApp only",
          {r["channel"] for r in sales} <= {"Store", "Online", "WhatsApp"})
    check("daily_sales: 5 categories",
          {r["category"] for r in sales} == {
              "Groceries", "Electronics", "Home & Kitchen",
              "Clothing", "Beauty & Care"})
    check("daily_sales: 25 products",
          len({r["product"] for r in sales}) == 25)
    check("daily_sales: 387 distinct orders",
          len({r["order_id"] for r in sales}) == 387)
    check("daily_sales: 117 distinct customers",
          len({r["customer_id"] for r in sales}) == 117)
    check("monthly_targets: 12 rows, all 2026 months",
          [r["month"] for r in targets] == [f"2026-{m:02d}" for m in range(1, 13)])
    check("monthly_targets: margin target 24.0 every month",
          all(float(r["gross_margin_pct_target"]) == 24.0 for r in targets))
    check("monthly_targets: returns target 4.5 every month",
          all(float(r["returns_rate_pct_target"]) == 4.5 for r in targets))
    check("monthly_targets: new-customer target 28 every month",
          all(int(r["new_customers_target"]) == 28 for r in targets))
    check("monthly_targets: all revenue targets > 0",
          all(float(r["revenue_target_pkr"]) > 0 for r in targets))
    check("monthly_prior_year: 12 rows, all 2025 months",
          [r["month"] for r in prior] == [f"2025-{m:02d}" for m in range(1, 13)])
    check("monthly_prior_year: all revenues > 0",
          all(float(r["revenue_pkr"]) > 0 for r in prior))
    check("monthly_channels: 36 rows (12 months x 3 channels)",
          len(chan_csv) == 36)
    check("monthly_channels: header is the 5 expected columns",
          list(chan_csv[0]) == ["month", "channel", "sessions",
                                "orders", "conversion_rate_pct"])
    check("monthly_channels: all sessions > 0",
          all(int(r["sessions"]) > 0 for r in chan_csv))
    chan_bad = [r for r in chan_csv
                if abs(float(r["conversion_rate_pct"])
                       - round(100 * int(r["orders"]) / int(r["sessions"]), 2)) > 0.01]
    check("monthly_channels: conversion = orders / sessions",
          not chan_bad, f"{len(chan_bad)} mismatches")
    jun_online = next(r for r in chan_csv
                      if r["month"] == "2026-06" and r["channel"] == "Online")
    check("monthly_channels: June Online sessions = 444 (year's highest)",
          int(jun_online["sessions"]) == 444)
    check("monthly_channels: June Online conversion = 1.8%",
          close(float(jun_online["conversion_rate_pct"]), 1.8))
    check("monthly_channels: June Online sessions is the year's max",
          int(jun_online["sessions"]) == max(int(r["sessions"]) for r in chan_csv))

    gross = sum(float(r["line_amount_pkr"]) for r in sales)
    ret = sum(float(r["line_amount_pkr"]) for r in sales if r["returned"] == "1")
    check("manifest: sale lines = CSV count",
          manifest["totals"]["sale_lines"] == len(sales))
    check("manifest: gross sales PKR 8,276,689.00",
          close(manifest["totals"]["gross_sales_pkr"], gross), f"{gross:,.2f}")
    check("manifest: returns PKR 446,911.00",
          close(manifest["totals"]["returns_pkr"], ret), f"{ret:,.2f}")
    check("manifest: net revenue = gross - returns",
          close(manifest["totals"]["net_revenue_pkr"], gross - ret))
    check("manifest: 655 lines is in the 600-900 brief range",
          600 <= manifest["totals"]["sale_lines"] <= 900)

    # ---- determinism: regenerating must be byte-identical ----
    before = hashlib.sha256(
        (ROOT / "data" / "raw" / "daily_sales.csv").read_bytes()).hexdigest()
    r = subprocess.run([sys.executable, str(ROOT / "src" / "generate_data.py")],
                       capture_output=True, text=True)
    after = hashlib.sha256(
        (ROOT / "data" / "raw" / "daily_sales.csv").read_bytes()).hexdigest()
    check("generate_data.py is deterministic (byte-identical re-run)",
          r.returncode == 0 and before == after)

    # ================= 3. Database =================
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    q = lambda sql: conn.execute(sql).fetchone()[0]
    check("db: fact_sales has 655 rows", q("SELECT COUNT(*) FROM fact_sales") == 655)
    check("db: dim_product has 25 rows", q("SELECT COUNT(*) FROM dim_product") == 25)
    check("db: dim_customer has 117 rows", q("SELECT COUNT(*) FROM dim_customer") == 117)
    check("db: monthly_kpi has 12 rows", q("SELECT COUNT(*) FROM monthly_kpi") == 12)
    check("db: category_monthly has 60 rows (12 x 5)",
          q("SELECT COUNT(*) FROM category_monthly") == 60)
    check("db: channel_monthly has 36 rows (12 x 3)",
          q("SELECT COUNT(*) FROM channel_monthly") == 36)
    check("db: monthly_targets has 12 rows",
          q("SELECT COUNT(*) FROM monthly_targets") == 12)
    check("db: monthly_prior_year has 12 rows",
          q("SELECT COUNT(*) FROM monthly_prior_year") == 12)
    check("db: monthly_channels has 36 rows",
          q("SELECT COUNT(*) FROM monthly_channels") == 36)
    check("db: no fact_sales orphans (customer FK)",
          q("SELECT COUNT(*) FROM fact_sales f LEFT JOIN dim_customer c "
            "ON c.customer_key = f.customer_key WHERE c.customer_key IS NULL") == 0)
    check("db: no fact_sales orphans (product FK)",
          q("SELECT COUNT(*) FROM fact_sales f LEFT JOIN dim_product p "
            "ON p.product_key = f.product_key WHERE p.product_key IS NULL") == 0)
    check("db: staging counts match the CSVs",
          q("SELECT COUNT(*) FROM stg_daily_sales") == len(sales)
          and q("SELECT COUNT(*) FROM stg_monthly_targets") == 12
          and q("SELECT COUNT(*) FROM stg_prior_year") == 12
          and q("SELECT COUNT(*) FROM stg_monthly_channels") == 36)

    db_kpi = {r["month"]: dict(r) for r in conn.execute(
        "SELECT * FROM monthly_kpi ORDER BY month")}
    db_var = {r["month"]: dict(r) for r in conn.execute(
        open(ROOT / "sql" / "03_target_variance.sql").read())}
    db_growth = {r["month"]: dict(r) for r in conn.execute(
        open(ROOT / "sql" / "02_growth.sql").read())}
    db_targets = {r["month"]: dict(r) for r in conn.execute(
        "SELECT * FROM monthly_targets")}
    db_prior = {r["month"]: dict(r) for r in conn.execute(
        "SELECT * FROM monthly_prior_year")}
    db_cats = [dict(r) for r in conn.execute(
        open(ROOT / "sql" / "04_category_mix.sql").read()
        .split("-- annual mix")[1])]
    db_chan = [dict(r) for r in conn.execute(
        "SELECT * FROM channel_monthly ORDER BY month, net_revenue_pkr DESC")]

    # ================= 4. Independent Python recompute =================
    first_order = {}
    for r in sorted(sales, key=lambda x: (x["sale_date"], x["order_id"])):
        first_order.setdefault(r["customer_id"], r["sale_date"][:7])
    for month in [f"2026-{m:02d}" for m in range(1, 13)]:
        rows = [r for r in sales if r["sale_date"][:7] == month]
        kept = [r for r in rows if r["returned"] == "0"]
        net = sum(float(r["line_amount_pkr"]) for r in kept)
        gross_m = sum(float(r["line_amount_pkr"]) for r in rows)
        ret_m = sum(float(r["line_amount_pkr"]) for r in rows if r["returned"] == "1")
        profit = sum((float(r["unit_price_pkr"]) - float(r["unit_cost_pkr"]))
                     * int(r["qty"]) for r in kept)
        orders = len({r["order_id"] for r in rows})
        new = sum(1 for c, fm in first_order.items() if fm == month)
        repeat = len({r["customer_id"] for r in rows
                      if first_order[r["customer_id"]] < month})
        k = db_kpi[month]
        check(f"{month}: net revenue", close(k["net_revenue_pkr"], net),
              f"db {k['net_revenue_pkr']:,.2f} vs recompute {net:,.2f}")
        check(f"{month}: gross sales", close(k["gross_sales_pkr"], gross_m))
        check(f"{month}: returns", close(k["returns_pkr"], ret_m))
        check(f"{month}: gross profit", close(k["gross_profit_pkr"], profit),
              f"db {k['gross_profit_pkr']:,.2f} vs recompute {profit:,.2f}")
        check(f"{month}: orders", k["orders"] == orders,
              f"db {k['orders']} vs recompute {orders}")
        check(f"{month}: new customers", k["new_customers"] == new,
              f"db {k['new_customers']} vs recompute {new}")
        check(f"{month}: repeat customers", k["repeat_customers"] == repeat,
              f"db {k['repeat_customers']} vs recompute {repeat}")
        check(f"{month}: margin %",
              close(k["gross_margin_pct"], round(100 * profit / net, 2), 0.05))
        check(f"{month}: returns rate %",
              close(k["returns_rate_pct"], round(100 * ret_m / gross_m, 2), 0.05))
        check(f"{month}: avg order value",
              close(k["avg_order_value_pkr"], round(net / orders, 2)))

    annual_net = sum(k["net_revenue_pkr"] for k in db_kpi.values())
    annual_gross = sum(k["gross_sales_pkr"] for k in db_kpi.values())
    annual_ret = sum(k["returns_pkr"] for k in db_kpi.values())
    annual_profit = sum(k["gross_profit_pkr"] for k in db_kpi.values())
    check("annual: net revenue PKR 7,829,778.00",
          close(annual_net, 7_829_778.00), f"{annual_net:,.2f}")
    check("annual: gross - returns = net",
          close(annual_gross - annual_ret, annual_net))
    check("annual: gross margin 23.01%",
          close(round(100 * annual_profit / annual_net, 2), 23.01, 0.05))
    check("annual: 387 orders",
          sum(k["orders"] for k in db_kpi.values()) == 387)
    check("annual: category revenue sums to monthly net revenue",
          close(sum(c["net_revenue_pkr"] for c in db_cats), annual_net))
    check("annual: category shares sum to 100%",
          close(sum(c["share_pct"] for c in db_cats), 100.0, 0.1))
    check("category: Electronics is the largest (58.4%)",
          db_cats[0]["category"] == "Electronics"
          and close(db_cats[0]["share_pct"], 58.44, 0.1))
    check("category: 5 categories in the annual mix", len(db_cats) == 5)
    check("category: Electronics margin is the lowest (18.1%)",
          db_cats[0]["margin_pct"] == min(c["margin_pct"] for c in db_cats))
    check("category: Clothing margin is the highest (37.9%)",
          max(db_cats, key=lambda c: c["margin_pct"])["category"] == "Clothing")

    # ---- channel recompute, from the CSVs ----
    for row in db_chan:
        m, ch = row["month"], row["channel"]
        rows = [r for r in sales if r["sale_date"][:7] == m and r["channel"] == ch]
        kept = [r for r in rows if r["returned"] == "0"]
        net = sum(float(r["line_amount_pkr"]) for r in kept)
        orders = len({r["order_id"] for r in rows})
        sessions = int(next(c["sessions"] for c in chan_csv
                            if c["month"] == m and c["channel"] == ch))
        check(f"channel {m} {ch}: net revenue",
              close(row["net_revenue_pkr"], net),
              f"db {row['net_revenue_pkr']:,.2f} vs recompute {net:,.2f}")
        check(f"channel {m} {ch}: orders", row["orders"] == orders,
              f"db {row['orders']} vs recompute {orders}")
        check(f"channel {m} {ch}: sessions", row["sessions"] == sessions)
        check(f"channel {m} {ch}: conversion %",
              close(row["conversion_pct"],
                    round(100 * orders / sessions, 2), 0.05))
    check("channel: 36 channel-months", len(db_chan) == 36)
    check("channel: shares sum to 100% every month",
          all(close(sum(r["share_pct"] for r in db_chan
                        if r["month"] == m), 100.0, 0.1)
              for m in [f"2026-{i:02d}" for i in range(1, 13)]))

    # ================= 5. RAG rules, re-implemented =================
    for month in [f"2026-{m:02d}" for m in range(1, 13)]:
        k, t, v = db_kpi[month], db_targets[month], db_var[month]
        check(f"{month}: revenue RAG",
              v["revenue_rag"] == rag_revenue(k["net_revenue_pkr"],
                                              t["revenue_target_pkr"]),
              f"sql {v['revenue_rag']}")
        check(f"{month}: orders RAG",
              v["orders_rag"] == rag_revenue(k["orders"], t["orders_target"]))
        check(f"{month}: margin RAG",
              v["margin_rag"] == rag_margin(k["gross_margin_pct"],
                                            t["gross_margin_pct_target"]))
        check(f"{month}: returns RAG",
              v["returns_rag"] == rag_returns(k["returns_rate_pct"],
                                              t["returns_rate_pct_target"]))
        check(f"{month}: new-customers RAG",
              v["new_customers_rag"] == rag_new(k["new_customers"],
                                                t["new_customers_target"]))
    rag_counts = {"GREEN": 0, "AMBER": 0, "RED": 0}
    for v in db_var.values():
        rag_counts[v["revenue_rag"]] += 1
    check("revenue RAG year: 5 green / 5 amber / 2 red",
          rag_counts == {"GREEN": 5, "AMBER": 5, "RED": 2}, str(rag_counts))

    # ================= 6. Growth =================
    for i, month in enumerate([f"2026-{m:02d}" for m in range(1, 13)]):
        k, g = db_kpi[month], db_growth[month]
        py = db_prior["2025-" + month[5:]]
        check(f"{month}: YoY revenue %",
              close(g["revenue_yoy_pct"],
                    round(100 * (k["net_revenue_pkr"] - py["revenue_pkr"])
                          / py["revenue_pkr"], 2), 0.05))
        if i > 0:
            prev = db_kpi[f"2026-{i:02d}"]["net_revenue_pkr"]
            check(f"{month}: MoM revenue %",
                  close(g["revenue_mom_pct"],
                        round(100 * (k["net_revenue_pkr"] - prev) / prev, 2),
                        0.05))
    check("growth: June MoM is -32.32%",
          close(db_growth["2026-06"]["revenue_mom_pct"], -32.32, 0.05))
    check("growth: August MoM is +45.42%",
          close(db_growth["2026-08"]["revenue_mom_pct"], 45.42, 0.05))
    check("growth: December MoM is +5.05%",
          close(db_growth["2026-12"]["revenue_mom_pct"], 5.05, 0.05))
    check("growth: December YoY is +15.09%",
          close(db_growth["2026-12"]["revenue_yoy_pct"], 15.09, 0.05))

    # ================= 7. Targets vs the plan =================
    for month in [f"2026-{m:02d}" for m in range(1, 13)]:
        planned = manifest["plan"][month]["planned_revenue_pkr"]
        check(f"{month}: revenue target = plan x 1.03",
              close(db_targets[month]["revenue_target_pkr"], planned * 1.03))
    check("targets: December missed by PKR 95",
          close(db_kpi["2026-12"]["net_revenue_pkr"]
                - db_targets["2026-12"]["revenue_target_pkr"], -95.0))

    # ================= 8. Story rules, re-implemented =================
    mom = {m: db_growth[m]["revenue_mom_pct"] for m in db_growth
           if db_growth[m]["revenue_mom_pct"] is not None}
    dip_month = min(mom, key=mom.get)
    check("story: dip month is June 2026", dip_month == "2026-06", dip_month)
    check("story: dip is the largest MoM fall",
          mom["2026-06"] == min(mom.values()))
    check("story: July has the year's fewest orders (13)",
          db_kpi["2026-07"]["orders"] == 13
          and db_kpi["2026-07"]["orders"]
          == min(k["orders"] for k in db_kpi.values()))
    check("story: December is the year's biggest month",
          max(db_kpi, key=lambda m: db_kpi[m]["net_revenue_pkr"]) == "2026-12")
    check("story: January is the year's weakest month",
          min(db_kpi, key=lambda m: db_kpi[m]["net_revenue_pkr"]) == "2026-01")
    h1_rev = sum(k["net_revenue_pkr"] for m, k in db_kpi.items() if m < "2026-07")
    h2_rev = sum(k["net_revenue_pkr"] for m, k in db_kpi.items() if m >= "2026-07")
    check("story: H2 beats H1 by PKR 1,191,936",
          close(h2_rev - h1_rev, 1_191_936.0), f"{h2_rev - h1_rev:,.0f}")
    check("story: H2 is +35.9% on H1",
          close(round(100 * (h2_rev - h1_rev) / h1_rev, 1), 35.9, 0.05))
    chan_h = {}
    for half, cond in (("H1", lambda m: m < "2026-07"),
                       ("H2", lambda m: m >= "2026-07")):
        chan_h[half] = {}
        for ch in ("Store", "Online", "WhatsApp"):
            chan_h[half][ch] = sum(r["net_revenue_pkr"] for r in db_chan
                                   if cond(r["month"]) and r["channel"] == ch)
    driver = max(("Store", "Online", "WhatsApp"),
                 key=lambda ch: chan_h["H2"][ch] - chan_h["H1"][ch])
    check("story: recovery driver is Online", driver == "Online", driver)
    check("story: Online H1 revenue PKR 736,707",
          close(chan_h["H1"]["Online"], 736_707.0))
    check("story: Online H2 revenue PKR 2,109,489",
          close(chan_h["H2"]["Online"], 2_109_489.0))
    check("story: Online growth +186.3%",
          close(round(100 * (chan_h["H2"]["Online"] - chan_h["H1"]["Online"])
                      / chan_h["H1"]["Online"], 1), 186.3, 0.05))
    check("story: Online share H1 22.2% -> H2 46.8%",
          close(round(100 * chan_h["H1"]["Online"] / h1_rev, 1), 22.2, 0.05)
          and close(round(100 * chan_h["H2"]["Online"] / h2_rev, 1), 46.8, 0.05))
    check("story: December margin (22.2%) is below January's (24.1%)",
          db_kpi["2026-12"]["gross_margin_pct"]
          < db_kpi["2026-01"]["gross_margin_pct"])
    check("story: December returns rate is 21.28%",
          close(db_kpi["2026-12"]["returns_rate_pct"], 21.28, 0.05))
    check("story: December returned 6 lines",
          db_kpi["2026-12"]["returned_lines"] == 6)
    dec_elec_ret = q(
        "SELECT SUM(f.line_amount_pkr) FROM fact_sales f "
        "JOIN dim_product p ON p.product_key = f.product_key "
        "WHERE f.month = '2026-12' AND f.returned = 1 "
        "AND p.category = 'Electronics'")
    check("story: December Electronics returns PKR 231,365",
          close(dec_elec_ret, 231_365.0), f"{dec_elec_ret:,.2f}")

    # ================= 9. Workbook structure (formulas present) ====
    wb = load_workbook(XLSX)
    check("workbook: 5 sheets in order",
          wb.sheetnames == ["Dashboard", "Monthly Story", "Category & Margin",
                            "Channels", "Data Dictionary"],
          str(wb.sheetnames))
    ms = wb["Monthly Story"]
    for cell in ("D2", "F2", "I2", "L2", "N2", "O3", "B14"):
        check(f"workbook: Monthly Story {cell} is a live formula",
              isinstance(ms[cell].value, str)
              and ms[cell].value.startswith("="), str(ms[cell].value))
    dash = wb["Dashboard"]
    for cell, fn in (("C10", "MAXIFS"), ("C11", "MINIFS"), ("C12", "AGGREGATE")):
        check(f"workbook: Dashboard {cell} uses _xlfn.{fn}",
              isinstance(dash[cell].value, str)
              and dash[cell].value.startswith("=_xlfn." + fn),
              str(dash[cell].value))
    check("workbook: Dashboard C6 (annual revenue) is a formula",
          isinstance(dash["C6"].value, str) and dash["C6"].value.startswith("="))
    check("workbook: Dashboard E10 (best month name) is an INDEX/MATCH formula",
          isinstance(dash["E10"].value, str)
          and "INDEX" in dash["E10"].value and "MATCH" in dash["E10"].value)
    check("workbook: Dashboard E11 (weakest month name) is an INDEX/MATCH formula",
          isinstance(dash["E11"].value, str)
          and "INDEX" in dash["E11"].value and "MATCH" in dash["E11"].value)
    check("workbook: Dashboard has 2 embedded chart images",
          len(dash._images) == 2, str(len(dash._images)))
    cm = wb["Category & Margin"]
    check("workbook: Category & Margin G2 is a live total formula",
          isinstance(cm["G2"].value, str) and cm["G2"].value.startswith("="))
    check("workbook: Category & Margin N2 is a live margin formula",
          isinstance(cm["N2"].value, str) and cm["N2"].value.startswith("="))
    ch = wb["Channels"]
    check("workbook: Channels E2 is a live total formula",
          isinstance(ch["E2"].value, str) and ch["E2"].value.startswith("="))
    check("workbook: Channels F2 is a live share formula",
          isinstance(ch["F2"].value, str) and ch["F2"].value.startswith("="))
    check("workbook: Channels O2 is a live conversion formula",
          isinstance(ch["O2"].value, str) and ch["O2"].value.startswith("="))

    # ================= 10. LibreOffice recalc =================
    recalc_dir = ROOT / "outputs" / ".recalc"
    if recalc_dir.exists():
        shutil.rmtree(recalc_dir)
    recalc_dir.mkdir()
    r = subprocess.run(["soffice", "--headless", "--calc", "--convert-to",
                        "xlsx", "--outdir", str(recalc_dir), str(XLSX)],
                       capture_output=True, text=True, timeout=180)
    check("libreoffice recalc ran", r.returncode == 0, r.stderr.strip()[:200])
    wb2 = load_workbook(recalc_dir / XLSX.name, data_only=True)
    ms2, cm2, ch2, d2 = (wb2["Monthly Story"], wb2["Category & Margin"],
                         wb2["Channels"], wb2["Dashboard"])
    for i, month in enumerate([f"2026-{m:02d}" for m in range(1, 13)]):
        row = i + 2
        check(f"recalc: {month} revenue",
              close(ms2.cell(row=row, column=2).value,
                    db_kpi[month]["net_revenue_pkr"]),
              str(ms2.cell(row=row, column=2).value))
        check(f"recalc: {month} margin %",
              close(ms2.cell(row=row, column=6).value,
                    db_kpi[month]["gross_margin_pct"] / 100, 0.001))
        check(f"recalc: {month} AOV",
              close(ms2.cell(row=row, column=4).value,
                    db_kpi[month]["avg_order_value_pkr"], 0.05))
    check("recalc: annual total revenue",
          close(ms2["B14"].value, annual_net), str(ms2["B14"].value))
    check("recalc: Dec AOV", close(ms2["D13"].value, 25894.43, 0.05),
          str(ms2["D13"].value))
    check("recalc: Dec margin %", close(ms2["F13"].value, 0.2221, 0.001),
          str(ms2["F13"].value))
    check("recalc: Dec returns %", close(ms2["I13"].value, 0.2128, 0.001),
          str(ms2["I13"].value))
    check("recalc: Dec repeat %", close(ms2["L13"].value, 0.6129, 0.001),
          str(ms2["L13"].value))
    check("recalc: Dec YoY %", close(ms2["N13"].value, 0.1509, 0.001),
          str(ms2["N13"].value))
    check("recalc: Dec MoM %", close(ms2["O13"].value, 0.0505, 0.001),
          str(ms2["O13"].value))
    check("recalc: Jan MoM is blank (no previous month)",
          ms2["O2"].value in (None, ""))
    check("recalc: June MoM %", close(ms2["O7"].value, -0.3232, 0.001),
          str(ms2["O7"].value))
    check("recalc: Dashboard annual revenue",
          close(d2["C6"].value, annual_net), str(d2["C6"].value))
    check("recalc: Dashboard annual profit",
          close(d2["C7"].value, annual_profit), str(d2["C7"].value))
    check("recalc: Dashboard margin %",
          close(d2["C8"].value, annual_profit / annual_net, 0.001),
          str(d2["C8"].value))
    check("recalc: Dashboard AOV",
          close(d2["C9"].value, round(annual_net / 387, 2), 0.05),
          str(d2["C9"].value))
    check("recalc: Dashboard best month (MAXIFS) = 906,305",
          close(d2["C10"].value, 906_305.0), str(d2["C10"].value))
    check("recalc: Dashboard best month name = Dec 2026",
          d2["E10"].value == "Dec 2026", str(d2["E10"].value))
    check("recalc: Dashboard weakest month (MINIFS) = 430,991",
          close(d2["C11"].value, 430_991.0), str(d2["C11"].value))
    check("recalc: Dashboard weakest month name = Jan 2026",
          d2["E11"].value == "Jan 2026", str(d2["E11"].value))
    check("recalc: Dashboard average month (AGGREGATE) = 652,481.50",
          close(d2["C12"].value, 652_481.5, 0.05), str(d2["C12"].value))
    check("recalc: Dashboard June dip = -32.32%",
          close(d2["C13"].value, -0.3232, 0.001), str(d2["C13"].value))
    for i, month in enumerate([f"2026-{m:02d}" for m in range(1, 13)]):
        row = i + 2
        check(f"recalc: Category & Margin {month} total",
              close(cm2.cell(row=row, column=7).value,
                    db_kpi[month]["net_revenue_pkr"]),
              str(cm2.cell(row=row, column=7).value))
    check("recalc: Category & Margin annual total",
          close(cm2["G14"].value, annual_net), str(cm2["G14"].value))
    check("recalc: Category Electronics annual revenue",
          close(cm2["B14"].value, 4_575_971.0), str(cm2["B14"].value))
    check("recalc: Category Clothing annual margin 37.95%",
          close(cm2["Q14"].value, 0.3795, 0.001), str(cm2["Q14"].value))
    check("recalc: Category blended margin 23.01%",
          close(cm2["S14"].value, 0.2301, 0.001), str(cm2["S14"].value))
    for i, month in enumerate([f"2026-{m:02d}" for m in range(1, 13)]):
        row = i + 2
        check(f"recalc: Channels {month} total",
              close(ch2.cell(row=row, column=5).value,
                    db_kpi[month]["net_revenue_pkr"]),
              str(ch2.cell(row=row, column=5).value))
    check("recalc: Channels annual total",
          close(ch2["E14"].value, annual_net), str(ch2["E14"].value))
    check("recalc: Channels June Online conversion 1.8%",
          close(ch2.cell(row=7, column=16).value, 0.018, 0.001),
          str(ch2.cell(row=7, column=16).value))
    check("recalc: Channels December Online conversion 5.0%",
          close(ch2.cell(row=13, column=16).value, 0.05, 0.001),
          str(ch2.cell(row=13, column=16).value))
    check("recalc: Channels December Online share 48.7%",
          close(ch2.cell(row=13, column=7).value, 0.4874, 0.001),
          str(ch2.cell(row=13, column=7).value))
    errors = []
    for ws in wb2.worksheets:
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str) and c.value.startswith("#"):
                    errors.append(f"{ws.title}!{c.coordinate}={c.value}")
    check("recalc: zero error values in the workbook", not errors,
          "; ".join(errors[:5]))
    shutil.rmtree(recalc_dir)

    # ================= 11. PDF =================
    check("pdf: exists and is over 20 KB",
          PDF.exists() and PDF.stat().st_size > 20_000,
          f"{PDF.stat().st_size} bytes" if PDF.exists() else "missing")
    r = subprocess.run(["pdfinfo", str(PDF)], capture_output=True, text=True)
    pages = [ln for ln in r.stdout.splitlines() if ln.startswith("Pages:")]
    n_pages = int(pages[0].split(":")[1]) if pages else 0
    check("pdf: 2-3 pages (the brief)", 2 <= n_pages <= 3, str(pages))
    r = subprocess.run(["pdftotext", str(PDF), "-"], capture_output=True, text=True)
    text = r.stdout
    for needle in ("7,829,778", "906,305", "478,741", "2,109,489",
                   "58.4%", "18.1%", "37.9%", "Situation", "Complication",
                   "Turning point", "Resolution", "Three decisions"):
        check(f"pdf text: contains {needle!r}", needle in text)

    # ================= 12. summary.json =================
    s = json.loads(SUMMARY.read_text())
    check("summary: annual net revenue matches the DB",
          close(s["annual"]["net_revenue_pkr"], annual_net))
    check("summary: annual orders = 387", s["annual"]["orders"] == 387)
    check("summary: annual margin 23.01%",
          close(s["annual"]["gross_margin_pct"], 23.01, 0.05))
    check("summary: dip month is June 2026",
          s["dip"]["month"] == "2026-06")
    check("summary: dip MoM -32.32%",
          close(s["dip"]["revenue_mom_pct"], -32.32, 0.05))
    check("summary: recovery driver is Online",
          s["recovery_driver"]["channel"] == "Online")
    check("summary: recovery driver growth +186.3%",
          close(s["recovery_driver"]["growth_pct"], 186.3, 0.05))
    check("summary: counter-intuitive top category is Electronics",
          s["counter_intuitive"]["top_revenue_category"] == "Electronics")
    check("summary: counter-intuitive top margin category is Clothing",
          s["counter_intuitive"]["top_margin_category"] == "Clothing")
    check("summary: best month is December 2026",
          s["best_month"]["month"] == "2026-12")
    check("summary: worst month is January 2026",
          s["worst_month"]["month"] == "2026-01")
    check("summary: story has all 5 beats",
          set(s["story"]) == {"situation", "complication", "turning_point",
                              "resolution", "counter_intuitive"})
    check("summary: 3 decisions", len(s["decisions"]) == 3)
    check("summary: decisions name the driver and the finding",
          "Online" in s["decisions"][0]["decision"]
          and "Clothing" in s["decisions"][2]["decision"])
    check("summary: attention list has 8 items", len(s["attention"]) == 8)
    check("summary: 12 monthly rows", len(s["monthly"]) == 12)
    check("summary: narrative names the annual figure",
          "7,829,778" in " ".join(s["narrative"]))
    check("summary: narrative names the dip month",
          "June" in " ".join(s["narrative"]))

    # ================= 13. Charts =================
    for name in ("monthly_revenue_trend.png", "category_revenue_vs_margin.png",
                 "channel_share_conversion.png", "top5_before_after.png"):
        p = ROOT / "outputs" / name
        check(f"chart: {name} exists and is over 10 KB",
              p.exists() and p.stat().st_size > 10_000)

    # ---- chart totals = workbook total = PDF total ----
    check("cross-check: chart trend total = workbook total",
          close(sum(m["net_revenue_pkr"] for m in s["monthly"]), annual_net))
    check("cross-check: PDF annual figure = workbook total",
          "7,829,778" in text
          and close(ms2["B14"].value, annual_net))

    # ================= 14. Power BI docs =================
    model = (ROOT / "powerbi" / "model.md").read_text()
    check("powerbi: model doc names the star-lite schema",
          "star-lite" in model.lower() or "star schema" in model.lower())
    for table in ("fact_sales", "dim_product", "dim_customer",
                  "monthly_targets", "monthly_prior_year",
                  "monthly_channels", "dim_date"):
        check(f"powerbi: model doc covers {table}", table in model)
    check("powerbi: model doc explains the June story (444 sessions)",
          "444" in model)
    dax = (ROOT / "powerbi" / "dax_measures.md").read_text()
    measures = ["Total Revenue", "Gross Sales", "Returns Amount",
                "Returns Rate %", "Gross Profit", "Gross Margin %",
                "Total Orders", "Average Order Value", "Online Share %",
                "Channel Conversion %"]
    for m in measures:
        check(f"powerbi: DAX measure present — {m}", m in dax)
    check("powerbi: DAX verification table has the December revenue",
          "906,305" in dax)
    check("powerbi: DAX verification table has the annual revenue",
          "7,829,778" in dax)
    check("powerbi: DAX verification table has the June conversion",
          "1.8%" in dax)
    check("powerbi: DAX verification table has the Online H1→H2 growth",
          "186.3%" in dax)
    check("powerbi: DAX doc warns about the December returns trap",
          "244,941" in dax)
    guide = (ROOT / "powerbi" / "build_guide.md").read_text()
    check("powerbi: build guide covers data, model, measures, story page",
          all(word in guide for word in
              ("Get the data", "Model it", "measures", "story page")))
    check("powerbi: build guide is a 15-minute build",
          "15 minutes" in guide)
    check("powerbi: build guide honestly notes no .pbix is shipped",
          "No .pbix is shipped" in guide)

    # ================= 15. README + package note =================
    readme = (ROOT / "README.md").read_text()
    for needle in ("7,829,778", "906,305", "430,991", "478,741",
                   "117 customers", "SAMPLE", "655 sale lines", "2,109,489",
                   "58.4%", "Sutlej Store"):
        check(f"README: contains {needle!r}", needle in readme)
    check("README: channel table has the real H1 Store revenue",
          "2,105,654" in readme)
    note = (ROOT / "PACKAGE-NOTE.md").read_text()
    for needle in ("$20", "$65", "$140",
                   "turn your sales data into a story"):
        check(f"PACKAGE-NOTE: contains {needle!r}", needle in note)
    check("PACKAGE-NOTE: tier-led ($65/$140) — Standard and Premium lead",
          "Standard" in note and "Premium" in note)

    # ================= 16. Review-week regression locks (Dec 2026) ====
    # matplotlib 3.6.3 has no Python 3.12 wheel — a fresh clone could not
    # install the requirements at all. The pin must stay 3.8.4.
    reqs = (ROOT / "requirements.txt").read_text()
    check("regression: requirements pin matplotlib==3.8.4",
          "matplotlib==3.8.4" in reqs)
    check("regression: requirements no longer pins matplotlib==3.6.3",
          "matplotlib==3.6.3" not in reqs)
    check("regression: README pin row says matplotlib==3.8.4",
          "matplotlib==3.8.4" in readme)
    # Exact category margins from the raw lines: Clothing 37.9469% and
    # Beauty & Care 31.9474% — at 1dp that is 37.9% / 31.9%, NOT the
    # 38.0% / 32.0% the 2dp SQL values round to. The workbook's live
    # formulas display 37.9% / 31.9%; the README must agree with them.
    check("regression: README Clothing margin is 37.9% (exact 1dp)",
          "37.9%" in readme and "38.0%" not in readme)
    check("regression: README Beauty & Care margin is 31.9% (exact 1dp)",
          "31.9%" in readme and "32.0%" not in readme)
    check("regression: PACKAGE-NOTE Clothing margin is 37.9%",
          "37.9%" in note and "38.0%" not in note)
    check("regression: summary narrative says Clothing keeps 37.9%",
          "37.9%" in " ".join(s["narrative"])
          and "38.0%" not in " ".join(s["narrative"]))
    check("regression: decision 3 shift value is PKR 19,891 (exact)",
          "19,891" in s["decisions"][2]["why"])
    check("regression: workbook recalc Clothing margin displays 37.9%",
          round(100 * cm2["Q14"].value, 1) == 37.9)
    check("regression: DAX doc Clothing margin is 37.9%",
          "37.9%" in dax and "38.0%" not in dax)
    # Returned lines: 25, not 30 (the old data/README figure).
    dreadme = (ROOT / "data" / "README.md").read_text()
    check("regression: data/README says 25 lines came back",
          "25 lines came back" in dreadme
          and "30 lines came back" not in dreadme)
    check("regression: returned lines = 25 (CSV, manifest, summary agree)",
          sum(1 for r in sales if r["returned"] == "1") == 25
          and manifest["totals"]["returned_lines"] == 25
          and s["annual"]["returned_lines"] == 25)
    # June Online conversion fell from 4.09% (May) to 1.80% — to 44% of
    # May's level, so "halved" understates the fall. No "halved" anywhere.
    may_conv = next(c["conversion_rate_pct"] for c in chan_csv
                    if c["month"] == "2026-05" and c["channel"] == "Online")
    jun_conv = next(c["conversion_rate_pct"] for c in chan_csv
                    if c["month"] == "2026-06" and c["channel"] == "Online")
    check("regression: May Online conversion 4.09% / June 1.80%",
          close(float(may_conv), 4.09) and close(float(jun_conv), 1.80))
    check("regression: June is 44% of May's conversion, not a half",
          close(float(jun_conv) / float(may_conv), 0.44, 0.01))
    check("regression: no 'halved' conversion claim in README/data/README/model",
          "halved" not in readme and "halved" not in dreadme
          and "halved" not in model)

    # Round-2 regression: generated outputs follow the data, not the
    # SAMPLE's names/shape/causes; numpy is not imported undeclared.
    builders = ""
    for name in ("analyze.py", "build_report.py"):
        builders += (ROOT / "src" / name).read_text()
    check("regression: no sample names/causes hardcoded in analyze/report",
          all(x not in builders for x in
              ("Electronics", "Clothing", "Home & Kitchen", "courier",
               "stockout", "2026-06", "2026-12", "655")))
    check("regression: dip channel is computed (Online in the sample)",
          s["dip"]["channel"] == "Online"
          and s["dip"]["channel_sessions"] == 444)
    check("regression: growth category is computed (Home & Kitchen)",
          s["recovery_driver"]["growth_category"] == "Home & Kitchen"
          and close(s["recovery_driver"]["growth_category_growth_pkr"],
                    534492.0))
    check("regression: build_charts does not import undeclared numpy",
          "numpy" not in (ROOT / "src" / "build_charts.py").read_text())
    check("regression: load_data guards inputs before deleting the DB",
          "missing input file" in (ROOT / "src" / "load_data.py").read_text())
    check("regression: channel SQL keeps channels without sessions rows",
          "LEFT JOIN monthly_channels" in
          (ROOT / "sql" / "05_channel_story.sql").read_text())

    conn.close()
    print(f"\n{CHECKS - len(FAILURES)}/{CHECKS} checks passed")
    if FAILURES:
        print(f"{len(FAILURES)} FAILURES:")
        for f in FAILURES:
            print(f"  - {f}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
