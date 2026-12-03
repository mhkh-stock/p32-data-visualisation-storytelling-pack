# P32 — Data Visualisation Storytelling Pack: make my data tell the story

**Client (SAMPLE):** Sutlej Store — fictional general store, Multan
· **Period:** January–December 2026 · **Status: SAMPLE delivery on synthetic data**
**Tools:** SQL (SQLite, star schema) · Python (data + checks) · Excel (live formulas, MAXIFS/MINIFS/AGGREGATE) · Power BI (DAX)
**Deliverable:** `outputs/storytelling_pack_SAMPLE.pdf` (3 pages) +
`outputs/storytelling_dashboard_SAMPLE.xlsx` + `powerbi/` — a
dashboard and a narrative report that turn the year's numbers into
three decisions the owner can act on

> ⚠️ **What this is and is not.** Sutlej Store, the customers, the
> products and the 655 sale lines are synthetic SAMPLE data,
> generated in this repo with a fixed seed — not a real shop's
> books. What is real is the method: the same daily-lines →
> monthly-KPI → channel/category → narrative pipeline, the same
> story rules (the dip is the largest month-on-month fall, the
> recovery driver is the channel with the largest H2−H1 growth,
> the finding is the top-revenue category's margin against the
> top-margin category's share), and the same Power BI model run
> unchanged on the client's real sales export, and every number in
> the pack is recomputed from the loaded lines, never typed. The
> story is not asserted — each beat is a computed fact.

## Business question it answers

> "Make my data tell the story."

An owner does not want a dashboard to explore — they want the
story: what happened, why it happened, and what to do next, with
the numbers behind each claim. This delivery is that story, rebuilt
from the sales lines: a slow start, a mid-year dip with a named
cause, a recovery driven by one channel, and one finding that
changes the plan — plus three decisions, each with the figures
that justify it.

## The story in one paragraph

Sutlej Store started 2026 slowly (January PKR 430,991), fell
32.3% in June when the courier disruption cut Online conversion
from 4.1% to 1.8% on 444 sessions, and came back through Online — 22.2% of
revenue in H1 to 46.8% in H2 — to finish at PKR 7,829,778 with
December the biggest month at PKR 906,305. The twist: Electronics
is 58.4% of revenue at 18.1% margin, the lowest of any category,
while Clothing keeps 37.9% — and the busiest month is not the most
profitable per rupee (December 22.2% margin, below January's 24.1%).

## The method (plainly stated)

**Ingest:** 4 SAMPLE files — `daily_sales.csv` (655 sale lines,
Jan–Dec 2026), `monthly_targets.csv` (the management plan, 12
rows), `monthly_prior_year.csv` (2025 monthly totals, so YoY is
computed, not typed), `monthly_channels.csv` (sessions per channel
per month, so conversion is computed, not typed) — loaded verbatim
into staging, then typed into the star schema (`dim_product`,
`dim_customer`, `fact_sales`).

**Define:** every KPI is defined once, in `sql/01_monthly_kpi.sql` —
net revenue = gross sales − returns (a returned line earns
nothing), gross margin = profit on kept lines ÷ net revenue,
new customer = first order in that month, repeat customer =
ordered before that month, conversion = orders ÷ sessions. The
workbook's formulas, the PDF and the DAX measures all re-implement
the same definitions, and `src/checks.py` proves the three agree.

**Story rules (written as code, not as prose):** the dip month is
the largest month-on-month revenue fall in `sql/02_growth.sql`;
the recovery driver is the channel with the largest H2−H1 revenue
growth in `sql/05_channel_story.sql`; the counter-intuitive finding
is the top-revenue category's margin against the top-margin
category's share in `sql/04_category_mix.sql`. `src/analyze.py`
computes all three from the database and writes the sentences —
so if the data changed, the story would change with it.

**Limits, stated upfront:** this is SAMPLE data — a fictional
store, one year only, 655 lines. A real pack has its own products,
its own targets and its own channels; the scripts take the client's
files as inputs. The pack never invents a sale, a session or a
customer — a missing month is shown as missing, not filled — and
the story rules are the set this sample was built to show.

## What is inside

| File | What it does |
|---|---|
| `outputs/storytelling_pack_SAMPLE.pdf` | The deliverable: 3-page narrative — Situation → Complication → Turning point → Resolution → 3 decisions, with the 4 charts |
| `outputs/storytelling_dashboard_SAMPLE.xlsx` | The deliverable: Dashboard (KPIs + 2 embedded charts + story + decisions) + Monthly Story + Category & Margin + Channels + Data Dictionary, all live formulas |
| `outputs/summary.json` | Machine-readable headline numbers + the story + the 3 decisions |
| `outputs/monthly_revenue_trend.png` | Monthly net revenue vs target, dip + recovery annotated |
| `outputs/category_revenue_vs_margin.png` | Revenue bars + margin markers — the counter-intuitive finding |
| `outputs/channel_share_conversion.png` | Channel revenue share (stacked) + Online conversion % |
| `outputs/top5_before_after.png` | Top 5 products by annual revenue, first half vs second half |
| `data/raw/daily_sales.csv` (655 lines) | The SAMPLE sale lines, Jan–Dec 2026 |
| `data/raw/monthly_targets.csv` (12 rows) | The management plan (targets set before the year) |
| `data/raw/monthly_prior_year.csv` (12 rows) | 2025 monthly totals for YoY |
| `data/raw/monthly_channels.csv` (36 rows) | Sessions per channel per month for conversion |
| `data/raw/data_manifest.json` | Counts + the plan the checks verify against |
| `data/processed/sutlej.db` | The built database: staging + star schema + monthly_kpi + category_monthly + channel_monthly (NOT committed; rebuilds from the scripts) |
| `data/README.md` | Data dictionary + the plan behind the numbers |
| `data/schema.sql` | Staging + star schema |
| `sql/01_monthly_kpi.sql` | The KPI table — the definition of every KPI in the pack |
| `sql/02_growth.sql` | MoM and YoY growth queries (also names the dip month) |
| `sql/03_target_variance.sql` | Actual vs target, variance %, RAG |
| `sql/04_category_mix.sql` | Category mix by month + annual (names the finding) |
| `sql/05_channel_story.sql` | Channel share + conversion, H1 vs H2 (names the driver) |
| `powerbi/model.md` | Star-lite model: tables, grain, relationships |
| `powerbi/dax_measures.md` | 10 DAX measures + the verification table they must match |
| `powerbi/build_guide.md` | Step-by-step: data in → model → measures → story page (15 min) |
| `src/generate_data.py` | Generates the 4 SAMPLE files (seed 32, deterministic) |
| `src/load_data.py` | Loads the files into SQLite, builds the KPI tables |
| `src/analyze.py` | Headline numbers + the story → outputs/summary.json |
| `src/build_charts.py` | The 4 charts (matplotlib renders) |
| `src/build_workbook.py` | Builds the workbook: 5 sheets, live formulas incl. _xlfn. MAXIFS/MINIFS/AGGREGATE |
| `src/build_report.py` | Builds the 3-page narrative PDF |
| `src/checks.py` | Verification suite — 150+ automated checks, all passing (incl. LibreOffice recalc) |
| `requirements.txt` | Pinned: `openpyxl==3.1.2`, `reportlab==5.0.1`, `matplotlib==3.8.4` (Python 3.12) |

## How it fits together

```
data/raw/daily_sales.csv (655) ──▶ stg_daily_sales ──▶ fact_sales (655)
data/raw/monthly_targets.csv (12) ──▶ stg_monthly_targets ──▶ monthly_targets (12)
data/raw/monthly_prior_year.csv (12) ──▶ stg_prior_year ──▶ monthly_prior_year (12)
data/raw/monthly_channels.csv (36) ──▶ stg_monthly_channels ──▶ monthly_channels (36)
        (src/load_data.py: load -> type -> star schema, data/schema.sql)
                                  │
                                  ▼
               sql/01_monthly_kpi.sql ──▶ monthly_kpi (12 months)
               sql/04_category_mix.sql ──▶ category_monthly (60 rows)
               sql/05_channel_story.sql ──▶ channel_monthly (36 rows)
                                  │
                                  ▼
               src/analyze.py ──▶ outputs/summary.json (+ the story)
                                  │
                                  ▼
               src/build_charts.py ──▶ 4 charts -> outputs/
               src/build_workbook.py ──▶ storytelling_dashboard_SAMPLE.xlsx
               src/build_report.py   ──▶ storytelling_pack_SAMPLE.pdf (3 pages)
                                  ▲ src/checks.py verifies all of it (incl. LibreOffice recalc)
```

## Headline numbers (SAMPLE — Sutlej Store, Jan–Dec 2026)

- **Net revenue PKR 7,829,778 · gross sales PKR 8,276,689 · returns PKR 446,911 (5.4%)**
- **387 orders · 655 sale lines · 117 customers · average order value PKR 20,232**
- **Gross profit PKR 1,801,749 · gross margin 23.01% (target 24.0%)**
- **Best month December PKR 906,305 · weakest January PKR 430,991 — a PKR 475,314 swing**
- **The dip: June −32.3% MoM (PKR 707,366 → PKR 478,741) · July: 13 orders, the year's fewest**
- **Recovery: H2 PKR 4,510,857 vs H1 PKR 3,318,921 (+35.9%) · Online +186.3% H1→H2**
- **Revenue RAG over the year: 5 GREEN · 5 AMBER · 2 RED**
- **Repeat rate climbed from 0% (January) to 61% (December)**

## Monthly revenue

| Month | Net revenue (PKR) | Margin | MoM | RAG |
|---|---|---|---|---|
| January | 430,991 | 24.1% | — | AMBER |
| February | 461,995 | 24.1% | +7.2% | AMBER |
| March | 596,445 | 21.9% | +29.1% | AMBER |
| April | 643,383 | 21.5% | +7.9% | AMBER |
| May | 707,366 | 22.4% | +9.9% | GREEN |
| June | 478,741 | 22.6% | −32.3% | RED |
| July | 476,107 | 20.5% | −0.6% | RED |
| August | 692,371 | 24.4% | +45.4% | GREEN |
| September | 794,111 | 23.9% | +14.7% | GREEN |
| October | 779,255 | 23.2% | −1.9% | GREEN |
| November | 862,708 | 24.6% | +10.7% | GREEN |
| December | 906,305 | 22.2% | +5.1% | AMBER |
| **2026 total** | **7,829,778** | **23.0%** | — | — |

## Category mix (annual)

| Category | Net revenue (PKR) | Share | Margin |
|---|---|---|---|
| Electronics | 4,575,971 | 58.4% | 18.1% |
| Home & Kitchen | 1,643,792 | 21.0% | 29.9% |
| Groceries | 679,860 | 8.7% | 22.1% |
| Clothing | 604,027 | 7.7% | 37.9% |
| Beauty & Care | 326,128 | 4.2% | 31.9% |

Electronics carries the shop — 58.4% of revenue at 18.1% margin —
which is why the blended margin caps at ~23% and why the old 26%
margin plan was replaced honestly instead of quietly missed every
month.

## Channel mix (first half vs second half)

| Channel | H1 revenue (PKR) | H1 share | H2 revenue (PKR) | H2 share | H1→H2 |
|---|---|---|---|---|---|
| Online | 736,707 | 22.2% | 2,109,489 | 46.8% | +186.3% |
| Store | 2,105,654 | 63.4% | 1,788,865 | 39.7% | −15.0% |
| WhatsApp | 476,560 | 14.4% | 612,503 | 13.6% | +28.5% |

Online is the recovery driver: its share of revenue more than
doubled, and its conversion recovered from 1.8% in June to 5.0% in
December. Store is still the biggest single channel in H1 — the
story is a shift, not a collapse.

## Three decisions

1. **Put the next rupee of stock and ads behind Online and Home &
   Kitchen, not the shop floor.** Online grew +186.3% from H1 to
   H2 (PKR 736,707 to PKR 2,109,489), and the categories that
   travelled with it grew too — Electronics added PKR 554,837 and
   Home & Kitchen added PKR 534,492 (+96.4%); Store's share fell
   from 63.4% to 39.7% over the same period.
2. **Never let one courier or one supplier be a single point of
   failure again.** June cost PKR 228,625 of revenue in a single
   month (−32.3%) while Online sessions peaked at 444, and July had
   the year's fewest orders (13) because Electronics was out of
   stock.
3. **Sell more of what keeps the rupee — rebalance the mix toward
   Clothing and Home & Kitchen.** Electronics is 58.4% of revenue
   at 18.1% margin, while Clothing keeps 37.9% on PKR 604,027 of
   revenue; every PKR 100,000 shifted from Electronics to Clothing
   earns about PKR 19,891 more profit.

## What needs watching

- **June 2026: revenue −32.3% MoM** — Online conversion 1.8% on
  444 sessions (courier disruption).
- **July 2026: only 13 orders, the year's fewest** — Electronics
  stockout after the supplier delay.
- **December: biggest month (PKR 906,305) but margin 22.2%, below
  January's 24.1%** — the winter sale was Electronics-heavy.
- **December missed its revenue target by PKR 95** (PKR 906,305 vs
  PKR 906,400) — effectively exactly on plan.
- **December returns ran at 21.3%** — 6 lines, but PKR 231,365 of
  the PKR 244,941 was big-ticket Electronics coming back, not a
  broad quality problem.
- **Lowest-margin month: July 2026 at 20.5% margin.**
- **Returns ran at 5.4% of gross sales for the year** (PKR 446,911
  of PKR 8,276,689).
- **Repeat rate reached 61% in December, up from 0% in January.**

## Same logic, four ways — and they must agree

The headline numbers exist in four forms: the sale-line CSVs, the
SQL database, the workbook's formulas, and the report PDF (plus a
fifth, the DAX measures). `src/checks.py` recomputes all of them
from the raw files independently and compares them — a mistake in
any one shows up as a failure — including an independent
re-implementation of the monthly KPIs, the RAG rules, the channel
conversion and the story rules (dip month, recovery driver,
counter-intuitive finding) that must reproduce the database row for
row. The workbook's formulas were also recalculated in LibreOffice:
every total matches the recompute exactly, including the
`_xlfn.`-prefixed MAXIFS/MINIFS/AGGREGATE lookups, with zero error
values.

## Reproduce it (2 minutes)

```bash
pip install -r requirements.txt
python3 src/generate_data.py   # 4 SAMPLE files -> data/raw/
python3 src/load_data.py       # staging -> star schema -> data/processed/sutlej.db
python3 src/analyze.py         # headline numbers + the story -> outputs/summary.json
python3 src/build_charts.py    # 4 charts -> outputs/
python3 src/build_workbook.py  # outputs/storytelling_dashboard_SAMPLE.xlsx
python3 src/build_report.py    # outputs/storytelling_pack_SAMPLE.pdf (3 pages)
python3 src/checks.py          # verification suite — expect all passing
```

To reuse it for a real client: put their daily sales export in
place of the demo file (same column names, or update
`data/schema.sql` to their names), add their channel sessions to
`monthly_channels.csv`, set their targets in
`monthly_targets.csv`, and re-run steps 2–7 — the story, the
workbook and the PDF rebuild themselves from the new lines, and
the 10 DAX measures in `powerbi/dax_measures.md` stay with the
client for the Power BI build. The `.db` file is never committed;
it rebuilds from the scripts.
