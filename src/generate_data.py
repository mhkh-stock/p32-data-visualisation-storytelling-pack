"""P32 — generate the SAMPLE data for Sutlej Store, a fictional general
store in Multan.

The pack answers one question for the owner: "Make my data tell the
story." The data is synthetic, generated here with a fixed seed —
a fictional shop, not a real client's books. What is real is the
method: daily sale lines reconcile to the monthly KPI table, the
story (slow start, mid-year dip, recovery, counter-intuitive
finding) is designed into the plan and then EARNED by the generated
lines — every number in the pack is recomputed from those lines,
never typed.

The story, by design (and verified by src/checks.py):
  * Slow start: January–February are the year's weakest months.
  * Complication: June–July dip — June is the monsoon month AND
    the courier disruption month (Online orders collapse), July is
    the Electronics stockout month (supplier delay).
  * Turning point: August — Online returns with a second courier,
    and the Home & Kitchen push starts.
  * Resolution: September–December recovery, driven by Online +
    Home & Kitchen; December is the busiest month of the year.
  * Counter-intuitive finding: Electronics is the biggest revenue
    category but the LOWEST-margin one; Clothing earns the most
    profit per rupee. December, the busiest month, has the WORST
    margin — because the winter sale is Electronics-heavy.

Outputs (data/raw/):
  daily_sales.csv      — one row per sale line, Jan–Dec 2026
  monthly_targets.csv  — the management plan: one target row per month
  monthly_prior_year.csv — 2025 monthly totals, so YoY is computed
  monthly_channels.csv — sessions per channel per month, so channel
                         conversion is computed, not typed
  data_manifest.json   — counts + the plan the checks verify against

Seed 32, deterministic: re-running regenerates byte-identical files.
Usage:  python3 src/generate_data.py
"""
import csv
import json
import random
from calendar import monthrange
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
SEED = 32

# ---- the management plan (set before the year's sales) ----
# month: (planned revenue PKR, demand multiplier vs plan)
# Jun x0.65 = the dip (monsoon + courier disruption), Jul x0.70 =
# the stockout month, Aug onwards = the recovery.
PLAN = {
    1: (430_000, 0.97), 2: (470_000, 0.97), 3: (580_000, 1.02),
    4: (630_000, 1.02), 5: (680_000, 1.02), 6: (660_000, 0.65),
    7: (670_000, 0.70), 8: (660_000, 1.00), 9: (710_000, 1.02),
    10: (750_000, 1.03), 11: (830_000, 1.03), 12: (880_000, 1.02),
}
TARGET_STRETCH = 1.03      # targets sit 3% above the plan
MARGIN_TARGET_PCT = 24.0   # gross-margin % target, every month —
    # the blended margin the category mix actually yields
RETURNS_TARGET_PCT = 4.5   # returns-rate % target, every month
NEW_CUST_TARGET = 28       # new-customers target, every month
EXPECTED_NET_BASKET = 9_500  # realised average net basket, PKR —
    # used only to size the orders target (planned x 1.03 / basket)
RETURN_RATE = 0.04
CHANNELS = ["Store", "Online", "WhatsApp"]

# ---- per-month channel mix (line weights) ----
# Jun: Online collapses (courier disruption). Aug onwards Online
# climbs and becomes the recovery driver.
CHANNEL_WEIGHTS = {
    1: {"Store": 0.58, "Online": 0.27, "WhatsApp": 0.15},
    2: {"Store": 0.58, "Online": 0.27, "WhatsApp": 0.15},
    3: {"Store": 0.57, "Online": 0.28, "WhatsApp": 0.15},
    4: {"Store": 0.57, "Online": 0.28, "WhatsApp": 0.15},
    5: {"Store": 0.56, "Online": 0.29, "WhatsApp": 0.15},
    6: {"Store": 0.72, "Online": 0.12, "WhatsApp": 0.16},
    7: {"Store": 0.64, "Online": 0.20, "WhatsApp": 0.16},
    8: {"Store": 0.50, "Online": 0.34, "WhatsApp": 0.16},
    9: {"Store": 0.46, "Online": 0.38, "WhatsApp": 0.16},
    10: {"Store": 0.42, "Online": 0.42, "WhatsApp": 0.16},
    11: {"Store": 0.39, "Online": 0.45, "WhatsApp": 0.16},
    12: {"Store": 0.38, "Online": 0.46, "WhatsApp": 0.16},
}

# ---- per-month category mix (line weights) ----
# Base: Groceries lines are many but cheap; Electronics lines are
# few but big-ticket, so Electronics still leads revenue. Jul:
# Electronics halves (stockout). Aug–Dec: Home & Kitchen rises
# (the home-makeover push). Dec: Electronics surges (winter sale).
BASE_CAT_WEIGHT = {"Groceries": 0.34, "Electronics": 0.16,
                   "Home & Kitchen": 0.20, "Clothing": 0.17,
                   "Beauty & Care": 0.13}
CAT_WEIGHTS = {}
for _m in range(1, 13):
    CAT_WEIGHTS[_m] = dict(BASE_CAT_WEIGHT)
CAT_WEIGHTS[7] = {"Groceries": 0.38, "Electronics": 0.08,
                  "Home & Kitchen": 0.24, "Clothing": 0.17,
                  "Beauty & Care": 0.13}
for _m in (8, 9, 10, 11):
    CAT_WEIGHTS[_m] = {"Groceries": 0.30, "Electronics": 0.16,
                       "Home & Kitchen": 0.28, "Clothing": 0.16,
                       "Beauty & Care": 0.10}
CAT_WEIGHTS[12] = {"Groceries": 0.26, "Electronics": 0.30,
                   "Home & Kitchen": 0.20, "Clothing": 0.14,
                   "Beauty & Care": 0.10}

# ---- channel conversion (orders / sessions), by month ----
# Online conversion collapses in June (courier disruption: orders
# placed but never delivered) and recovers past its old level by
# October (second courier + easier checkout).
CONVERSION = {
    "Store": {m: 0.42 for m in range(1, 13)},
    "WhatsApp": {m: 0.18 for m in range(1, 13)},
    "Online": {1: 0.038, 2: 0.038, 3: 0.040, 4: 0.040, 5: 0.041,
               6: 0.018, 7: 0.025, 8: 0.040, 9: 0.045, 10: 0.050,
               11: 0.052, 12: 0.050},
}

PRODUCTS = [
    # (product, category, base price PKR, margin, qty range)
    ("Basmati Rice 10kg", "Groceries", 2900, 0.22, (1, 3)),
    ("Ghee 5kg", "Groceries", 3400, 0.22, (1, 2)),
    ("Sugar 5kg", "Groceries", 640, 0.22, (1, 4)),
    ("Tea 1kg", "Groceries", 1250, 0.22, (1, 3)),
    ("Flour 10kg", "Groceries", 1050, 0.22, (1, 3)),
    ("Cooking Oil 5L", "Groceries", 2950, 0.22, (1, 2)),
    ("Smartphone 5G", "Electronics", 52000, 0.18, (1, 1)),
    ("LED TV 43in", "Electronics", 46000, 0.18, (1, 1)),
    ("Washing Machine", "Electronics", 48000, 0.18, (1, 1)),
    ("Refrigerator", "Electronics", 78000, 0.18, (1, 1)),
    ("Ceiling Fan", "Electronics", 9200, 0.18, (1, 2)),
    ("Dinner Set 32pc", "Home & Kitchen", 12500, 0.30, (1, 2)),
    ("Pressure Cooker", "Home & Kitchen", 6800, 0.30, (1, 2)),
    ("Non-stick Cookware Set", "Home & Kitchen", 8900, 0.30, (1, 2)),
    ("Bed Sheet Set", "Home & Kitchen", 3400, 0.30, (1, 2)),
    ("Curtain Set", "Home & Kitchen", 5200, 0.30, (1, 2)),
    ("Lawn 3pc Suit", "Clothing", 5200, 0.38, (1, 2)),
    ("Men Kurta", "Clothing", 3400, 0.38, (1, 2)),
    ("Winter Shawl", "Clothing", 2600, 0.38, (1, 2)),
    ("Kids Suit", "Clothing", 2100, 0.38, (1, 2)),
    ("Formal Shirt", "Clothing", 2800, 0.38, (1, 2)),
    ("Perfume 100ml", "Beauty & Care", 4200, 0.32, (1, 2)),
    ("Face Cream", "Beauty & Care", 1800, 0.32, (1, 3)),
    ("Shampoo 1L", "Beauty & Care", 1150, 0.32, (1, 3)),
    ("Hair Oil", "Beauty & Care", 950, 0.32, (1, 3)),
]

FIRST = ["Ahmed", "Bilal", "Usman", "Ali", "Hassan", "Fatima", "Ayesha",
         "Zainab", "Omar", "Sana", "Imran", "Nadia", "Tariq", "Maryam",
         "Shahid", "Hina", "Kamran", "Rabia", "Faisal", "Mehwish"]
LAST = ["Khan", "Malik", "Sheikh", "Butt", "Chaudhry", "Raza", "Ahmed",
        "Hussain", "Qureshi", "Siddiqui", "Iqbal", "Anwar", "Gill",
        "Rana", "Baig", "Mirza"]


def pick_product(rng, month):
    weights = CAT_WEIGHTS[month]
    cats = list(weights)
    cat = rng.choices(cats, weights=[weights[c] for c in cats])[0]
    pool = [p for p in PRODUCTS if p[1] == cat]
    return rng.choice(pool)


def main():
    rng = random.Random(SEED)
    RAW.mkdir(parents=True, exist_ok=True)

    customers = [f"CUST-{i:03d}" for i in range(1, 601)]
    unseen = customers[:]
    rng.shuffle(unseen)
    seen = []
    lines = []
    order_seq = 0

    def make_order(order_date):
        """One order (1-3 lines) on a given date. Returns (lines, net)."""
        nonlocal order_seq
        order_seq += 1
        order_id = f"ORD-{order_date.strftime('%Y%m%d')}-{order_seq:04d}"
        if unseen and rng.random() < 0.30:
            cust = unseen.pop()
            seen.append(cust)
        else:
            cust = rng.choice(seen) if seen else unseen.pop()
            if cust not in seen:
                seen.append(cust)
        cw = CHANNEL_WEIGHTS[order_date.month]
        channel = rng.choices(list(cw), weights=[cw[c] for c in cw])[0]
        n_lines = 1 if rng.random() < 0.45 else (2 if rng.random() < 0.75 else 3)
        order_lines, order_net = [], 0.0
        for _ in range(n_lines):
            name, cat, price, margin, (qlo, qhi) = pick_product(rng, order_date.month)
            qty = rng.randint(qlo, qhi)
            unit_price = round(price * rng.uniform(0.92, 1.10))
            unit_cost = round(unit_price * (1 - margin)
                              * rng.uniform(0.98, 1.02), 2)
            amount = round(qty * unit_price, 2)
            returned = 1 if rng.random() < RETURN_RATE else 0
            order_lines.append({
                "order_id": order_id,
                "sale_date": order_date.isoformat(),
                "customer_id": cust,
                "customer_type": "",  # filled in after the loop
                "channel": channel,
                "product": name,
                "category": cat,
                "qty": qty,
                "unit_price_pkr": unit_price,
                "unit_cost_pkr": unit_cost,
                "line_amount_pkr": amount,
                "returned": returned,
            })
            if not returned:
                order_net += amount
        return order_lines, order_net

    # ---- month by month: keep taking orders on random days until the
    # month's net revenue reaches planned x demand multiplier. ----
    for month in range(1, 13):
        planned, mult = PLAN[month]
        days = monthrange(2026, month)[1]
        month_net_target = planned * mult
        cum_net = 0.0
        guard = 0
        while cum_net < month_net_target and guard < 600:
            guard += 1
            order_lines, order_net = make_order(
                date(2026, month, rng.randint(1, days)))
            lines.extend(order_lines)
            cum_net += order_net
    lines.sort(key=lambda l: (l["sale_date"], l["order_id"]))

    # recompute customer_type honestly: a customer's FIRST order is new,
    # every later order is repeat.
    first_order = {}
    for ln in lines:
        if ln["customer_id"] not in first_order:
            first_order[ln["customer_id"]] = ln["order_id"]
    for ln in lines:
        ln["customer_type"] = ("new" if first_order[ln["customer_id"]] == ln["order_id"]
                               else "repeat")

    with open(RAW / "daily_sales.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(lines[0]))
        w.writeheader()
        w.writerows(lines)

    # ---- monthly targets: the management plan, set before the year ----
    targets = []
    for month in range(1, 13):
        planned, _ = PLAN[month]
        targets.append({
            "month": f"2026-{month:02d}",
            "revenue_target_pkr": round(planned * TARGET_STRETCH),
            "orders_target": round(planned * TARGET_STRETCH / EXPECTED_NET_BASKET),
            "gross_margin_pct_target": MARGIN_TARGET_PCT,
            "returns_rate_pct_target": RETURNS_TARGET_PCT,
            "new_customers_target": NEW_CUST_TARGET,
        })
    with open(RAW / "monthly_targets.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(targets[0]))
        w.writeheader()
        w.writerows(targets)

    # ---- prior year (2025): monthly totals, same generator, so YoY is
    # computed from data — 2025 ran ~14% below the 2026 plan. ----
    prior = []
    for month in range(1, 13):
        planned, _ = PLAN[month]
        rev = round(planned * 0.86 * rng.uniform(0.94, 1.06))
        prior.append({
            "month": f"2025-{month:02d}",
            "revenue_pkr": rev,
            "orders": round(rev / EXPECTED_NET_BASKET),
            "new_customers": round(NEW_CUST_TARGET * rng.uniform(0.8, 1.1)),
        })
    with open(RAW / "monthly_prior_year.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(prior[0]))
        w.writeheader()
        w.writerows(prior)

    # ---- channel traffic: sessions per channel per month. Orders per
    # channel come from the generated lines; sessions = orders /
    # conversion, so conversion in the pack is computed, not typed. ----
    channel_orders = {}
    for ln in lines:
        key = (ln["sale_date"][:7], ln["channel"])
        channel_orders.setdefault(key, set()).add(ln["order_id"])
    chan_rows = []
    for month in range(1, 13):
        for ch in CHANNELS:
            orders = len(channel_orders.get((f"2026-{month:02d}", ch), set()))
            conv = CONVERSION[ch][month]
            sessions = round(orders / conv) if orders else 0
            chan_rows.append({
                "month": f"2026-{month:02d}",
                "channel": ch,
                "sessions": sessions,
                "orders": orders,
                "conversion_rate_pct": round(100 * orders / sessions, 2)
                if sessions else 0.0,
            })
    with open(RAW / "monthly_channels.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(chan_rows[0]))
        w.writeheader()
        w.writerows(chan_rows)

    # ---- manifest ----
    gross = sum(l["line_amount_pkr"] for l in lines)
    ret = sum(l["line_amount_pkr"] for l in lines if l["returned"])
    manifest = {
        "seed": SEED,
        "scenario": "Sutlej Store — fictional general store, Multan (SAMPLE)",
        "story": {
            "slow_start": "January–February are the year's weakest months",
            "dip": "June (monsoon + courier disruption) and July "
                   "(Electronics stockout)",
            "recovery_driver": "Online channel + Home & Kitchen, from August",
            "counter_intuitive": "Electronics is the biggest revenue "
                                 "category but the lowest-margin one",
        },
        "plan": {f"2026-{m:02d}": {"planned_revenue_pkr": p, "demand_multiplier": d}
                 for m, (p, d) in PLAN.items()},
        "target_stretch": TARGET_STRETCH,
        "totals": {
            "sale_lines": len(lines),
            "orders": len({l["order_id"] for l in lines}),
            "customers_seen": len(first_order),
            "gross_sales_pkr": round(gross, 2),
            "returns_pkr": round(ret, 2),
            "net_revenue_pkr": round(gross - ret, 2),
            "returned_lines": sum(l["returned"] for l in lines),
        },
    }
    with open(RAW / "data_manifest.json", "w") as f:
        json.dump(manifest, f, indent=2)

    print(f"sale lines: {len(lines)}, orders: {manifest['totals']['orders']}, "
          f"customers: {len(first_order)}")
    print(f"gross PKR {gross:,.2f} - returns PKR {ret:,.2f} "
          f"= net PKR {gross - ret:,.2f}")


if __name__ == "__main__":
    main()
