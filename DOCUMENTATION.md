# P32 — Data Visualisation Storytelling Pack: Full Documentation

I am Muhammad Hashir. I built this project as a sample delivery for a service I offer shop owners: take a year of sales lines and turn them into a story the owner can act on, with a dashboard, a narrative report, and three decisions.

This document explains the whole project in order. It covers the problem, the data, the database, the calculations, the story rules, the outputs, the checks, and the limits. Every number in this document comes from the code or the data in this repo. I checked each number before writing it.

One warning first, because it matters. The client is not real. Sutlej Store is a fictional general store in Multan. The 655 sale lines, the targets, the 2025 history, and the channel sessions are SAMPLE data. I generated them in this repo with a fixed seed, 32. They are not a real shop's books. What is real is the method. The same pipeline runs on a client's real sales export, and every number in the pack is recomputed from the loaded lines, never typed.

## 1. Overview

This project turns a year of daily sale lines into a story in five beats: Situation, Complication, Turning point, Resolution, and the finding that changes the plan. It ends with three decisions. Each decision carries the figures that justify it.

The inputs are four files: daily sale lines, monthly targets, prior-year monthly totals, and channel sessions per month. The outputs are:

- A 3-page narrative PDF, `outputs/storytelling_pack_SAMPLE.pdf`, with the five beats, four charts, three decisions, and a watch list.
- An Excel workbook, `outputs/storytelling_dashboard_SAMPLE.xlsx`, with 5 sheets. The headline numbers are live formulas. The best and weakest months use MAXIFS and MINIFS. The average month uses AGGREGATE.
- Four charts as PNG files: monthly revenue against target, category revenue against margin, channel share with conversion, and top 5 products in the first half against the second half.
- A SQLite database with a star schema, a monthly KPI table, a category table, and a channel table. The database file itself is not committed. It rebuilds from the scripts.
- Five SQL files that define every KPI and every story rule.
- A Power BI model document, a DAX measures document, and a step-by-step build guide. No .pbix file is shipped. The client builds it from their own data.
- A machine-readable `outputs/summary.json` with the headline numbers, the story, and the decisions.
- A verification suite, `src/checks.py`, with 685 checks. All 685 pass.

The sample year is January to December 2026. It holds 655 sale lines, 387 orders, and 117 customers. Net revenue is PKR 7,829,778. Gross margin is 23.01%.

The key design choice is that the story is computed, not written first. The dip month is the largest month-on-month revenue fall. The recovery driver is the channel with the largest second-half minus first-half revenue growth. The finding is the top-revenue category's margin against the top-margin category's share. `src/analyze.py` computes all three from the database and builds the sentences from the numbers. If the data changed, the story would change with it. Section 7 gives the exact rules, and section 12 states plainly where the wording still assumes this sample's shape.

The second design choice is that the headline numbers exist in several forms and they must agree. The raw CSVs, the SQL database, the workbook formulas, the PDF, and the JSON summary all carry the same totals. `src/checks.py` recomputes them from the raw files on its own and compares them. A mistake in any one form shows up as a failure. Section 9 explains the checks.

The tools are plain on purpose:

- Python 3.12. `openpyxl` for the workbook, `reportlab` for the PDF, and `matplotlib` for the charts. All three are pinned in `requirements.txt`.
- SQL on SQLite through Python's built-in `sqlite3` module. No database server.
- No pandas. The pipeline is SQL plus the Python standard library.

There is no server and no paid service in this project. Everything runs on one machine from the command line.

## 2. Business problem

An owner does not want a dashboard to explore. They want the story. What happened. Why it happened. What to do next. And the numbers behind each claim, so they can trust it.

A plain monthly report does not give that. It shows twelve revenue figures and leaves the owner to guess which month matters, which channel carried the recovery, and which category quietly eats the margin. The guesses are usually wrong, because the biggest revenue category is often not the one that keeps the money.

The business question behind this project is:

> "Make my data tell the story."

That gave me five requirements for the build:

1. **Name the beats from the data.** The dip, the recovery driver, and the counter-intuitive finding must be computed facts with a written rule each, not opinions typed into a report.
2. **Show the proof with the claim.** Every beat carries its figures, and four charts show the same numbers the words use.
3. **End with decisions.** Three decisions, each with the numbers that justify it and a concrete action. A story with no decision is entertainment.
4. **Keep one definition of every KPI.** Net revenue, margin, conversion, new customer, and repeat customer are defined once in SQL. The workbook, the PDF, and the DAX measures re-implement the same definitions, and the checks prove they agree.
5. **Make it re-runnable.** Next month's sales go in, the pack rebuilds, and the story updates. The client keeps the repo and the Power BI guide, not a black box.

One more requirement sits under all five: honesty about the sample. This delivery runs on synthetic data for a fictional store. The pack says so on the PDF, on the workbook, and in the README. The method is the product. The shop is not.

## 3. What it delivers

The deliverables are the narrative PDF and the Excel dashboard, backed by four charts, a database, five SQL files, a JSON summary, Power BI documents, and the checks.

An honest note on where the files live. The PDF, the workbook, the four charts, the raw data, and every script are in this GitHub repo. The one file that stays out of the repo is the database, `data/processed/sutlej.db`. The `.gitignore` excludes `*.db`, because the database rebuilds from the scripts. Section 13 lists every file and marks the local-only one.

**The narrative PDF** (`outputs/storytelling_pack_SAMPLE.pdf`, 3 pages, A4) carries, in order: the year in one line, a headline table with 6 rows, the monthly trend chart, the five story beats with the other three charts between them, the three decisions, an 8-item watch list, and a SAMPLE and method note. Every number and every month, channel, and category name in the report comes from `outputs/summary.json`, which comes from the database.

**The Excel workbook** (`outputs/storytelling_dashboard_SAMPLE.xlsx`, 5 sheets) carries:

- **Dashboard.** The year on one page. Eight KPI cards, each a live formula: annual net revenue, annual gross profit, gross margin, average order value, best month by MAXIFS with its name by INDEX and MATCH, weakest month by MINIFS with its name, average month by AGGREGATE, and the dip month's month-on-month fall. Below the cards sit the story in one paragraph, the three decisions, two embedded charts, and the SAMPLE note.
- **Monthly Story.** Twelve months and a total row. Net revenue, orders, gross profit, gross sales, returns, new customers, repeat customers, and prior-year revenue are values from the database. Average order value, margin %, returns rate %, repeat rate %, year-on-year %, and month-on-month % are live formulas. The total row is formulas too.
- **Category & Margin.** Monthly net revenue and gross profit for each of the 5 categories, with monthly totals, category totals, share %, and margin % as live formulas.
- **Channels.** Monthly revenue, orders, and sessions for each of the 3 channels, with share % and conversion % as live formulas.
- **Data Dictionary.** Every column, every KPI definition, the story rules, and the note on the `_xlfn.` prefix described in section 7.

**The four charts** are `monthly_revenue_trend.png` (monthly net revenue bars against the target line, with the dip and the recovery annotated), `category_revenue_vs_margin.png` (revenue bars with margin markers), `channel_share_conversion.png` (stacked channel share with the driver channel's conversion line), and `top5_before_after.png` (the top 5 products by annual revenue, first half against second half).

**The database and SQL.** `data/schema.sql` builds staging tables and the star schema. The five files in `sql/` build the monthly KPI table, the growth query, the target variance query with RAG status, the category mix, and the channel story. Section 6 describes the tables. Section 7 describes the logic.

**The Power BI documents.** `powerbi/model.md` describes a star-lite model: tables, grain, relationships, and calculated columns. `powerbi/dax_measures.md` gives 10 numbered DAX measures plus 6 bonus growth and target measures, with a verification table the built model must match. `powerbi/build_guide.md` is the step-by-step build: data in, model, measures, story page, publish and refresh. Section 12 is plain about what is not proven here: no .pbix is shipped, and I did not build this model inside Power BI Desktop for this sample.

**The JSON summary** (`outputs/summary.json`) holds the annual figures, the best and worst months, the dip, the recovery driver, both halves by channel and category, the category mix, the top 5 products in each half, the 12 monthly rows, the 36 channel-month rows, the story, the decisions, and the watch list.

**Checks.** `src/checks.py` runs 685 checks over the raw files, the database, an independent recompute, the RAG rules, growth, targets, the story rules, the workbook formulas recalculated in LibreOffice, the PDF, the JSON, the charts, the Power BI documents, and the README. All 685 pass. Section 9 lists what they cover.

**Package note.** `PACKAGE-NOTE.md` describes how I sell this as a service, with three tiers. That file is about the offer, not the build, so I only mention it here and in the file list.

What this project does not deliver is just as clear. It does not explain causes the data cannot see. It does not forecast. It does not publish a live Power BI workspace. Section 12 covers these limits in full.

## 4. Data

All four input files are SAMPLE data. I generated them with `src/generate_data.py`, seed 32. Re-running the generator produces byte-identical files. I verified that on a clean copy before writing this document. Nothing here is a real shop's books.

| File | Rows | Grain |
|---|---|---|
| `data/raw/daily_sales.csv` | 655 | One row per sale line, January to December 2026 |
| `data/raw/monthly_targets.csv` | 12 | One row per month: the management plan |
| `data/raw/monthly_prior_year.csv` | 12 | One row per month of 2025: revenue, orders, new customers |
| `data/raw/monthly_channels.csv` | 36 | One row per channel per month: sessions, orders, conversion |
| `data/raw/data_manifest.json` | — | The seed, the plan, and the totals the checks verify against |

`daily_sales.csv` has 12 columns: `order_id`, `sale_date`, `customer_id`, `customer_type`, `channel`, `product`, `category`, `qty`, `unit_price_pkr`, `unit_cost_pkr`, `line_amount_pkr`, and `returned`. The grain is one sale line. An order has 1 to 3 lines: 175 orders have 1 line, 156 have 2, and 56 have 3. Every order sits on one date, with one customer and one channel.

The sample holds 25 products in 5 categories: Groceries, Electronics, Home & Kitchen, Clothing, and Beauty & Care. It holds 3 channels: Store, Online, and WhatsApp. It holds 117 customers. A customer's first order is marked `new` in `customer_type`. Every later order is marked `repeat`. The KPI table does not trust that column. It recomputes new and repeat from each customer's first order date.

`line_amount_pkr` is quantity times unit price on every line. `unit_cost_pkr` is the unit price times one minus the category margin, jittered by up to 2%. The category margins in the generator are Groceries 22%, Electronics 18%, Home & Kitchen 30%, Clothing 38%, and Beauty & Care 32%. `returned` is 1 when the line came back in full. There are 25 returned lines in the year.

The story is designed into the plan and then earned by the generated lines. The generator holds a planned revenue and a demand multiplier for each month. It keeps taking orders on random days until the month's net revenue reaches planned times multiplier. June runs at 0.65 of plan and July at 0.70. Those two multipliers make the dip. From August the Online channel weight climbs, which makes the recovery. December's category weights push Electronics up, which makes the biggest month a low-margin month. The checks then prove each beat from the finished lines. They do not take the plan's word for it.

Targets sit 3% above the plan. The margin target is 24.0% every month. The returns target is 4.5% every month. The new-customer target is 28 every month. The orders target is the revenue target divided by PKR 9,500, the expected net basket the generator assumes. Section 12 notes what that does to the orders and new-customer targets: they sit well above what the sample months reach.

Prior-year revenue is the 2026 plan times 0.86, jittered by up to 6%. Channel sessions are orders divided by a conversion rate set per channel per month: Store 42%, WhatsApp 18%, and Online between 3.8% and 5.2%, dipping to 1.8% in June. So conversion in the pack is computed from sessions and loaded orders. It is never typed into a report. But the sessions themselves come from the generator's conversion settings. On a real client pack, sessions come from the client's own channel reports. That difference matters, and section 12 states it.

Three facts about this data shape everything downstream, so I state them here:

- **Electronics lines are few and big.** 102 of 655 lines, but PKR 4,575,971 of net revenue. Groceries are the opposite: 195 lines, PKR 679,860.
- **December returns are heavy and narrow.** 6 lines came back in December, PKR 244,941, which is 21.3% of the month's gross sales. Four of those lines are Electronics worth PKR 231,365.
- **One year only.** There is no second year of sale lines. Year-on-year uses the 12 prior-year monthly totals, nothing finer.

`data/README.md` in the repo carries the same dictionary and the plan behind the numbers. I left it untouched when adding this document.

## 5. Architecture / pipeline

The pipeline has six stages: generate, load, analyse, chart, workbook, report. The checks sit over all of it.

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

**Generate.** `src/generate_data.py` writes the four SAMPLE files and the manifest into `data/raw/`. Seed 32 makes it deterministic. This stage exists for the sample only. On a client pack, the client's export replaces these files and this stage does not run. That matters: running the generator overwrites whatever is in `data/raw/`. Section 10 and section 12 both say so.

**Load.** `src/load_data.py` first checks that all 8 input files exist: the schema, the four raw files, and the three SQL files it runs. If one is missing, it stops with a named failure and does not touch the old database. Then it deletes the old database file and rebuilds it. The four CSVs land in staging tables verbatim, as text. Then typed inserts build the dimensions, the fact table, and the three monthly tables. Then it runs `sql/01_monthly_kpi.sql`, `sql/04_category_mix.sql`, and `sql/05_channel_story.sql` to build the KPI, category, and channel tables. `sql/02_growth.sql` and `sql/03_target_variance.sql` are queries, not tables. `src/analyze.py` runs them when it needs growth and variance.

**Analyse.** `src/analyze.py` reads the KPI, target, prior-year, category, and channel tables. It runs the growth, variance, and annual category queries. It computes the annual figures, both halves, the dip, the driver, the finding, the top 5 products in each half, the story sentences, the three decisions, and the 8-item watch list. It writes all of it to `outputs/summary.json`. That file is the single source the workbook text, the PDF, and the README quote.

**Chart.** `src/build_charts.py` reads `summary.json` and the database and renders the four PNG charts with matplotlib. The dip and recovery annotations come from the computed story, not from fixed month names. The top 5 chart queries the database itself, by annual revenue.

**Workbook.** `src/build_workbook.py` reads the database tables and `summary.json`. It writes values from the database and live formulas for every derived column, total, share, and dashboard card. It embeds the monthly trend and category charts as images on the Dashboard sheet. It needs the charts built first.

**Report.** `src/build_report.py` reads only `summary.json` and the four chart PNGs. It lays out the 3-page PDF with reportlab. It needs the charts built first too.

**Checks.** `src/checks.py` recomputes everything from the raw CSVs in Python, without the pipeline code, and compares the database, the workbook after a LibreOffice recalculation, the PDF text, the JSON, the charts, the Power BI documents, and the README. Section 9 gives the groups.

The order matters in two places. The workbook and the report embed chart images, so charts build before both. The workbook and report also read `summary.json`, so analyse runs before both. Section 10 gives the full order in five steps.

## 6. Database design

The database is one SQLite file, `data/processed/sutlej.db`. It holds 13 tables: 4 staging tables, 2 dimensions, 1 fact table, 3 monthly input tables, and 3 built summary tables.

**Staging tables** hold the SAMPLE files verbatim, all text, exactly as exported. `stg_daily_sales` holds 655 rows. `stg_monthly_targets` holds 12. `stg_prior_year` holds 12. `stg_monthly_channels` holds 36. Each has a `row_no` primary key, the 1-based line in the source file. Staging is the audit trail. If a typed value looks wrong, the original text is still there to compare.

**Dimensions:**

| Table | Grain | Rows | Keys and notes |
|---|---|---|---|
| `dim_product` | One row per product | 25 | `product_key` primary key. `product_name` unique. Carries `category`, `base_price_pkr`, and `margin_pct`. |
| `dim_customer` | One row per customer | 117 | `customer_key` primary key. `customer_id` unique, as in the source. Carries `first_order_id` and `first_order_date`. |

Two honest notes on the dimensions. `base_price_pkr` is the average unit price the product actually sold at in the lines, not the generator's list price. And `margin_pct` in `dim_product` is the category margin from a fixed map in `src/load_data.py` for the 5 sample categories, with a computed fallback for any other category. The profit figures do not use this column. They use each line's own price and cost. So a wrong value here would mislead a reader, not change a total. Section 12 keeps this on the list.

**Fact table.** `fact_sales` holds 655 rows, one per sale line. Columns: `sale_key` primary key, `order_id`, `sale_date`, `month` as YYYY-MM text, `customer_key` and `product_key` as foreign keys to the dimensions, `channel`, `qty`, `unit_price_pkr`, `unit_cost_pkr`, `line_amount_pkr`, `gross_profit_pkr` computed at load as price minus cost times quantity, and `returned` as 0 or 1. The foreign keys are declared in the schema. SQLite does not enforce them unless foreign key checks are switched on, and the loader does not switch them on. The checks prove there are no orphan rows instead. Section 12 notes this.

**Monthly input tables:**

| Table | Grain | Rows | Notes |
|---|---|---|---|
| `monthly_targets` | One row per month | 12 | `month` primary key. Revenue, orders, margin %, returns %, and new-customer targets, typed from staging. |
| `monthly_prior_year` | One row per month of 2025 | 12 | `month` primary key. Revenue, orders, new customers. |
| `monthly_channels` | One row per channel per month | 36 | Composite primary key of month and channel. Holds `sessions` only. Orders and conversion are recomputed from the fact table, so the CSV's own orders and conversion columns do not enter the database. |

**Built summary tables.** These three are created by SQL files as `CREATE TABLE AS` statements, so they carry no primary keys or foreign keys of their own:

| Table | Built by | Rows | Grain |
|---|---|---|---|
| `monthly_kpi` | `sql/01_monthly_kpi.sql` | 12 | One row per month: orders, net revenue, gross sales, returns, gross profit, margin %, returns rate %, average order value, new customers, repeat customers, active customers, repeat rate %, sale lines, returned lines. |
| `category_monthly` | `sql/04_category_mix.sql` | 60 | One row per month per category: sale lines, net revenue, returns, gross profit. 12 months times 5 categories, because every category sold in every month of the sample. |
| `channel_monthly` | `sql/05_channel_story.sql` | 36 | One row per month per channel: orders, sale lines, net revenue, share %, sessions, conversion %. |

`channel_monthly` is built from the fact table with a left join to `monthly_channels`. A channel with sale lines but no sessions row stays in the table, with sessions and conversion as NULL. It is never silently dropped. The other direction is not covered: a channel-month with sessions but no sale lines does not appear, because the table starts from sales. Section 12 notes that.

Relationships in plain words: each fact row points to one product and one customer. The monthly tables join to the KPI table on the month text. There is no date dimension in SQLite. The month text and the sale date carry the time logic. The Power BI model adds a date table of 365 days for 2026. Section 8 describes that model.

## 7. Transformation & analysis logic

Every KPI is defined once, in `sql/01_monthly_kpi.sql`. The workbook formulas, the PDF, the JSON, and the DAX measures re-implement the same definitions. The checks prove the forms agree.

**Core definitions:**

- **Net revenue** is gross sales minus returns. A returned line earns nothing. It is excluded from revenue and from gross profit, because the goods came back.
- **Gross sales** is the sum of every line amount, returned or not.
- **Returns** is the sum of returned line amounts. **Returns rate %** is returns divided by gross sales.
- **Gross profit** is price minus cost times quantity, summed over kept lines only. **Gross margin %** is gross profit divided by net revenue.
- **Orders** is the count of distinct order IDs. **Average order value** is net revenue divided by orders.
- **New customers** in a month are customers whose first order falls in that month, from `dim_customer`. **Repeat customers** ordered in that month and first ordered before it. A customer new in January who buys again in March counts as new once, in January, and as repeat in March. **Repeat rate %** is repeat divided by new plus repeat.
- **Conversion %** is orders divided by sessions, per channel per month, from `channel_monthly`.
- **Share %** is a channel's or category's net revenue divided by the month's or year's net revenue.

**Growth.** `sql/02_growth.sql` uses the `LAG` window function for month-on-month revenue and orders growth. January has no previous month, so its month-on-month value is NULL and the workbook shows it blank. Year-on-year joins each 2026 month to the same month of 2025 in `monthly_prior_year`. Both are plain ratios. No smoothing, no annualising.

**Target variance and RAG.** `sql/03_target_variance.sql` computes variance % as actual minus target, divided by target. The RAG rules are the pack's own:

- Revenue and orders: GREEN at or above target, AMBER from 95% of target, RED below 95%.
- Gross margin %: GREEN at or above target, AMBER within 2 points below, else RED.
- Returns rate %: GREEN at or below target, because lower is better, AMBER up to 1 point above, else RED.
- New customers: GREEN at or above target, AMBER from 80% of target, else RED.

The same rules are re-implemented in `src/checks.py`. The workbook does not carry RAG columns. RAG lives in the SQL, the JSON monthly rows for revenue, and the checks. I state that plainly because the README's workbook description can leave a reader expecting RAG in the sheets. It is not there.

**Category mix.** `sql/04_category_mix.sql` builds `category_monthly` and prints the annual mix: sale lines, net revenue, share %, gross profit, and margin % per category, ordered by net revenue.

**Channel story.** `sql/05_channel_story.sql` builds `channel_monthly`, prints the monthly channel rows, and prints the first half against second half table. The half split is computed from the KPI table: the first month of the second half is the month at position half the month count. For 12 months that is July 2026. `src/analyze.py` uses the same split: the month at index half the list length.

**Story rules.** These are the heart of the pack. Each rule is code in `src/analyze.py`:

- **Dip month:** the month with the smallest, most negative, month-on-month revenue change. In the sample that is June 2026 at −32.32%. The month after the dip and the turning point month are taken as the next month and the month after that. In the sample: July, then August.
- **Dip channel:** the channel with the largest conversion fall into the dip month, against the month before. In the sample that is Online, from 4.09% in May to 1.80% in June.
- **Recovery driver:** the channel with the largest second-half minus first-half net revenue growth, over every channel present in either half. In the sample that is Online, up PKR 1,372,782. The category driver is the same rule over categories: Electronics, up PKR 554,837. The growth category to push is the largest growth among categories whose margin beats the blended annual margin: Home & Kitchen, up PKR 534,492, which is +96.4%.
- **Counter-intuitive finding:** the top-revenue category's share and margin against the top-margin category's share and margin. In the sample: Electronics at 58.44% of revenue and 18.06% margin, against Clothing at 7.71% of revenue and 37.95% margin. The sentence also compares the biggest month's margin with the first month's margin.
- **Decisions:** three fixed templates filled with the computed driver, growth category, dip figures, and category margins. Decision 3 prices the mix shift: every PKR 100,000 moved from the top-revenue category to the top-margin category earns the margin difference on that amount. In the sample that is about PKR 19,891.

The templates assume the sample's shape: a fall, then a recovery, then a biggest month at the end. On data with a different shape the sentences can read wrong even when every number in them is right. Section 12 gives the exact cases. This is the pack's main honest limit, and I do not hide it.

**Workbook formulas.** Derived columns are live Excel formulas over the value columns. The Dashboard's best month uses MAXIFS, the weakest uses MINIFS, and the average month uses AGGREGATE with function 1 and option 6, average ignoring errors. These are post-2007 Excel functions. `openpyxl` writes them with the `_xlfn.` prefix, for example `=_xlfn.MAXIFS(...)`. Excel reads that form. LibreOffice needs the prefix to recalculate them. Without it, LibreOffice shows errors. The checks recalculate the workbook in LibreOffice and compare the results, including those three lookups, with zero error values.

**Rounding.** Money in the database and JSON is rounded to 2 decimals. Percentages in SQL are rounded to 2 decimals. Narrative text rounds to 1 decimal, from exact values where it matters. Category margins are the sharp case: Clothing's exact margin is 37.9469%, which is 37.9% at 1 decimal. The 2-decimal SQL value is 37.95%, which would round to 38.0% if rounded again. The narrative uses the exact margin, so it says 37.9%, matching the workbook's live formula. Beauty & Care is the same case: 31.9474% exact, 31.9% in words. The checks lock both.

## 8. Outputs

**`outputs/storytelling_pack_SAMPLE.pdf`** — 3 pages, A4. Page order: title and SAMPLE line, the year in one line, the 6-row headline table, the monthly trend chart, Situation, Complication, the channel chart, Turning point, Resolution, the category chart, the finding, the top 5 chart, the three decisions, the 8-item watch list, and the SAMPLE and method note. The headline table rows are annual net revenue, best month, weakest month, the dip, the recovery driver, and the biggest category. Each row shows the figure, the scale, and what it means.

**`outputs/storytelling_dashboard_SAMPLE.xlsx`** — 5 sheets: Dashboard, Monthly Story, Category & Margin, Channels, Data Dictionary. The Dashboard holds 8 KPI cards as live formulas, the story in one paragraph, the three decisions, and 2 embedded charts. Monthly Story holds 12 month rows and a total row, 15 columns wide. Category & Margin holds 12 month rows and a total row, 19 columns wide: revenue and profit per category, totals, shares, and margins. Channels holds 12 month rows and a total row, 17 columns wide: revenue, share, orders, sessions, and conversion per channel. Data Dictionary holds the definitions and rules in words. Across the workbook there are 306 live formula cells: 10 on Dashboard, 82 on Monthly Story, 114 on Category & Margin, and 100 on Channels. The value cells come from the database at build time. Editing a value cell moves the formulas. Adding a month means rebuilding, because the formula ranges are fixed to the built rows. Section 12 states that.

**The four charts:**

- `outputs/monthly_revenue_trend.png` — monthly net revenue bars against the target line. The dip month is annotated with its fall. The turning point is annotated with the driver channel and growth category. The title carries the SAMPLE label and the year.
- `outputs/category_revenue_vs_margin.png` — one bar per category for annual net revenue, with a margin marker per category on the second axis. This is the finding in one picture: the longest bar has the lowest marker.
- `outputs/channel_share_conversion.png` — stacked bars of channel revenue share per month, with the driver channel's conversion % as a line. The dip month's conversion is annotated.
- `outputs/top5_before_after.png` — the top 5 products by annual net revenue, first half bar against second half bar. If a product fell in the second half, the chart annotates it as the exception. In the sample that is LED TV 43in, PKR 326,936 in the first half and PKR 183,884 in the second.

One naming trap to know: the chart's top 5 is by annual revenue. The JSON summary's top 5 lists are per half. They are different sets. The first-half top 5 in the JSON includes LED TV 43in. The second-half top 5 includes Pressure Cooker instead. The chart's annual top 5 is Refrigerator, Smartphone 5G, Washing Machine, Dinner Set 32pc, and LED TV 43in. Both are correct. They answer different questions.

**`outputs/summary.json`** — the machine-readable pack. Top-level keys: project, client sample label, period, generated-from note, annual, best month, worst month, worst margin month, dip, after dip, turning point, recovery driver, halves, counter-intuitive finding, annual category mix, top 5 products per half, 12 monthly rows, 36 channel-month rows, story, decisions, attention list, and narrative. The story holds the 5 beats. The narrative holds the same 5 beats as a list.

**Power BI documents.** `powerbi/model.md` defines 7 tables: fact_sales at 655 rows, dim_product at 25, dim_customer at 117, monthly_targets at 12, monthly_prior_year at 12, monthly_channels at 36, and a generated dim_date at 365 days. Relationships are single-direction, one-to-many, from product, customer, and date into the fact table. Targets, channels, and prior year stay unconnected and join inside measures with TREATAS. Calculated columns add is_kept, net_amount, net_profit, and half on the fact table. `powerbi/dax_measures.md` gives the measures and a verification table: December revenue PKR 906,305, annual revenue PKR 7,829,778, June conversion 1.8% on 444 sessions, Online first half to second half PKR 736,707 to PKR 2,109,489, and the rest of the story numbers. `powerbi/build_guide.md` walks the build in five parts with time estimates: get the data in, model it, write the measures, build the story page, publish and refresh. The four PNG charts are the preview of what the Power BI page should look like.

**`data/processed/sutlej.db`** — the built database. Local only, never committed, rebuilt by `src/load_data.py`. Section 6 describes its 13 tables.

## 9. Data-quality checks

`src/checks.py` is the verification suite. It runs 685 checks in 16 groups. All 685 pass on the committed files, and all 685 pass again on a clean copy rebuilt from the committed inputs. I ran both before writing this document, with the pinned library versions from `requirements.txt`.

The checks recompute independently. They read the raw CSVs in Python and rebuild the monthly KPIs, the RAG rules, the channel conversion, and the story rules without using the pipeline code. Then they compare that recompute against the database, the JSON, the workbook after recalculation, the PDF, the charts, the Power BI documents, and the README. The groups:

1. **Files exist.** All 34 expected files, including the database, the workbook, the PDF, and the four charts. If any is missing, the suite stops early and says to rebuild first.
2. **Raw CSVs.** 655 lines, the exact 12-column header, all 12 months of 2026, ISO dates that are real calendar dates, no nulls in key fields, every line amount equals quantity times unit price, unit cost below unit price on every line, returned is 0 or 1 only, customer type and channel values in their allowed sets, 5 categories, 25 products, 387 orders, 117 customers, target and prior-year shapes, 36 channel rows, conversion equals orders divided by sessions in the CSV, June Online sessions 444 and conversion 1.8%, manifest totals, and generator determinism by re-running it in a scratch copy and comparing bytes.
3. **Database.** Row counts for fact, dimensions, KPI, category, channel, target, prior-year, and channel tables. No orphan fact rows on either foreign key. Staging counts match the CSVs.
4. **Independent recompute.** Every month's net revenue, gross sales, returns, gross profit, orders, new customers, repeat customers, margin %, returns rate %, and average order value, recomputed from the CSV and compared with `monthly_kpi`. Annual totals. Category revenue sums to annual net revenue. Category shares sum to 100%. Electronics largest, lowest margin. Clothing highest margin. Every channel-month's revenue, orders, sessions, and conversion. Channel shares sum to 100% every month.
5. **RAG rules.** All five RAG statuses for all 12 months, re-implemented in Python and compared with the SQL. Revenue RAG for the year: 5 GREEN, 5 AMBER, 2 RED.
6. **Growth.** Year-on-year for all 12 months and month-on-month for the 11 months that have a previous month, against the SQL. June −32.32%, August +45.42%, December +5.05% month-on-month and +15.09% year-on-year.
7. **Targets against the plan.** Each revenue target equals planned revenue times 1.03. December missed its target by PKR 95.
8. **Story rules.** Dip month is June 2026 and is the largest fall. July has the fewest orders, 13. December is the biggest month. January is the weakest. Second half beats first half by PKR 1,191,936, which is +35.9%. Driver is Online, PKR 736,707 to PKR 2,109,489, +186.3%, share 22.2% to 46.8%. December margin below January's. December returns rate 21.28%, 6 lines, PKR 231,365 from Electronics.
9. **Workbook structure.** Five sheets in order. Named cells are live formulas, including the `_xlfn.` MAXIFS, MINIFS, and AGGREGATE lookups and the INDEX and MATCH month names. Two embedded chart images on the Dashboard.
10. **LibreOffice recalc.** The workbook is recalculated headlessly in LibreOffice. Every month's revenue, margin, and average order value, the annual totals, December's derived figures, June's fall, the Dashboard cards including best month PKR 906,305, weakest month PKR 430,991, and average month PKR 652,481.50, category totals and margins, channel totals, shares, and conversions, and zero error values anywhere in the workbook.
11. **PDF.** Exists, over 20 KB, 2 to 3 pages by `pdfinfo`, and its extracted text contains the story headings and the three decisions heading.
12. **summary.json.** Annual figures, dip, driver, finding, best and worst months, 5 story beats, 3 decisions naming the driver and the top-margin category, 8 watch items, 12 monthly rows, and the narrative naming the annual figure and the dip month.
13. **Charts.** Each PNG exists and is over 10 KB. Cross-checks tie the chart trend total and the PDF annual figure to the workbook total.
14. **Power BI documents.** The model doc names the star-lite schema, covers each table, and explains the June sessions figure. Each named DAX measure is present. The verification table carries the December and annual revenue, the June conversion, and the Online growth. The build guide covers data, model, measures, and story page, states the 15-minute build, and honestly notes no .pbix is shipped.
15. **README and package note.** Named figures and phrases are present, including the real first-half Store revenue in the channel table and the tier prices in the package note.
16. **Regression locks.** The matplotlib pin is 3.8.4 and not 3.6.3. Clothing margin reads 37.9% and Beauty & Care 31.9%, never the double-rounded 38.0% and 32.0%, in the README, package note, narrative, workbook recalc, and DAX doc. The mix-shift value is PKR 19,891. Returned lines are 25 in the CSV, the manifest, the summary, and the data README. June conversion is 44% of May's level, and no document calls it halved. No sample names or causes are hardcoded in `analyze.py` or `build_report.py`. The dip channel and growth category are computed values. `build_charts.py` does not import undeclared numpy. The loader guards inputs before deleting the database. The channel SQL keeps channels without sessions rows.

What the checks do not prove matters too. They pin the sample: 655 lines, 387 orders, June dip, Online driver, and the exact totals. A real client pack with different data would fail those pinned checks until the expected values are updated. The recompute groups would still hold, because they derive expected values from whatever CSV is present. But the pinned groups would not. The checks also need LibreOffice and poppler tools on the machine for the recalc and PDF groups. Without them, those groups fail rather than skip. And the Power BI group checks the documents as text. It does not build the model in Power BI. Section 12 keeps all of this on the record.

## 10. How to run / reproduce

From a fresh clone, five steps. You need Python 3.12. For the checks in step 5 you also need LibreOffice and the poppler tools `pdfinfo` and `pdftotext` on the machine.

1. **Install the pinned libraries.**
   `pip install -r requirements.txt`
   This installs openpyxl 3.1.2, reportlab 5.0.1, and matplotlib 3.8.4.
2. **Load the database.**
   `python3 src/load_data.py`
   This builds `data/processed/sutlej.db` from the committed CSVs: staging, star schema, monthly KPI, category, and channel tables. It prints the loaded counts: 655 sale lines, 12 target months, 12 prior-year months, 36 channel-months.
3. **Analyse.**
   `python3 src/analyze.py`
   This writes `outputs/summary.json` and prints the annual revenue, the dip, the best and weakest months, the recovery driver, and the finding.
4. **Build the charts, workbook, and report, in that order.**
   `python3 src/build_charts.py` then `python3 src/build_workbook.py` then `python3 src/build_report.py`
   Charts first, because the workbook and the PDF embed them.
5. **Verify.**
   `python3 src/checks.py`
   Expect `685/685 checks passed` and exit code 0.

Two warnings. First, do not run `src/generate_data.py` on a client pack. It regenerates the SAMPLE files and overwrites `data/raw/`. On this sample it is safe and byte-identical, because the seed is fixed. The README's reproduce list includes it as the first build step for the sample. For a real client, put their daily sales export in place of `daily_sales.csv` with the same column names, their sessions in `monthly_channels.csv`, their targets in `monthly_targets.csv`, and their prior-year totals in `monthly_prior_year.csv`, then run steps 2 to 5. Second, the story wording assumes a dip-then-recovery year, and the checks pin the sample figures. On client data, read the story sentences against the numbers before sending, and update the pinned check values. Section 12 explains both.

## 11. Results

All figures below are the SAMPLE year, Sutlej Store, January to December 2026. I recomputed the headline figures from the raw CSV independently of the pipeline, and they match the database, the JSON, the workbook recalculation, and the PDF.

**The year:**

- Net revenue PKR 7,829,778. Gross sales PKR 8,276,689. Returns PKR 446,911, which is 5.4% of gross.
- Gross profit PKR 1,801,749. Gross margin 23.01%, against a 24.0% target.
- 387 orders. 655 sale lines. 117 customers. Average order value PKR 20,232.
- 25 returned lines. Average month PKR 652,481.50.
- Revenue RAG over the year: 5 GREEN, 5 AMBER, 2 RED. The RED months are June and July.

**The story:**

- Slow start: January PKR 430,991 is the weakest month. February is PKR 461,995. By May the shop does PKR 707,366 with 39 orders. The first half closes at PKR 3,318,921 across 170 orders.
- The dip: June falls 32.3% in one month, PKR 707,366 down to PKR 478,741. July stays down at PKR 476,107 with 13 orders, the fewest of any month. July is also the lowest-margin month at 20.51%.
- The fall shows in Online. June Online conversion is 1.8% on 444 sessions, the year's highest session count, down from 4.1% in May. June Online revenue is PKR 116,341.
- The turn: August revenue moves +45.4% in a month to PKR 692,371. Online conversion is back to 4.0%.
- The recovery: the second half closes at PKR 4,510,857, which is PKR 1,191,936 more than the first half, +35.9%. December is the biggest month at PKR 906,305 with 35 orders, +5.1% on November and +15.1% year-on-year.
- The driver: Online grows from PKR 736,707 in the first half to PKR 2,109,489 in the second, +186.3%. Its revenue share rises from 22.2% to 46.8%. Store moves the other way: PKR 2,105,654 and 63.4% in the first half, PKR 1,788,865 and 39.7% in the second. WhatsApp grows from PKR 476,560 to PKR 612,503, +28.5%.
- The categories that travelled with it: Electronics adds PKR 554,837 between halves. Home & Kitchen adds PKR 534,492, +96.4%, from PKR 554,650 to PKR 1,089,142.
- The finding: Electronics is 58.4% of revenue at 18.1% margin, the lowest margin of any category. Clothing is 7.7% of revenue and keeps 37.9%. December, the biggest month, runs at 22.2% margin, below January's 24.1%.
- December missed its revenue target by PKR 95: PKR 906,305 against PKR 906,400. December returns ran at 21.3%, 6 lines, PKR 231,365 of it from 4 Electronics lines.
- Repeat rate climbs from 0% in January to 61% in December. New customers total 117 across the year, which is every customer, because the sample starts with no customer base.

**Monthly revenue:**

| Month | Net revenue (PKR) | Orders | Margin | MoM | Revenue RAG |
|---|---|---|---|---|---|
| January | 430,991 | 29 | 24.1% | — | AMBER |
| February | 461,995 | 27 | 24.1% | +7.2% | AMBER |
| March | 596,445 | 23 | 21.9% | +29.1% | AMBER |
| April | 643,383 | 25 | 21.5% | +7.9% | AMBER |
| May | 707,366 | 39 | 22.4% | +9.9% | GREEN |
| June | 478,741 | 27 | 22.6% | −32.3% | RED |
| July | 476,107 | 13 | 20.5% | −0.6% | RED |
| August | 692,371 | 39 | 24.4% | +45.4% | GREEN |
| September | 794,111 | 40 | 23.9% | +14.7% | GREEN |
| October | 779,255 | 38 | 23.2% | −1.9% | GREEN |
| November | 862,708 | 52 | 24.6% | +10.7% | GREEN |
| December | 906,305 | 35 | 22.2% | +5.1% | AMBER |
| **2026 total** | **7,829,778** | **387** | **23.0%** | — | — |

**Category mix, annual:**

| Category | Sale lines | Net revenue (PKR) | Share | Margin |
|---|---|---|---|---|
| Electronics | 102 | 4,575,971 | 58.4% | 18.1% |
| Home & Kitchen | 146 | 1,643,792 | 21.0% | 29.9% |
| Groceries | 195 | 679,860 | 8.7% | 22.1% |
| Clothing | 125 | 604,027 | 7.7% | 37.9% |
| Beauty & Care | 87 | 326,128 | 4.2% | 31.9% |

**Channel mix, halves:**

| Channel | H1 revenue (PKR) | H1 share | H2 revenue (PKR) | H2 share | H1 to H2 |
|---|---|---|---|---|---|
| Online | 736,707 | 22.2% | 2,109,489 | 46.8% | +186.3% |
| Store | 2,105,654 | 63.4% | 1,788,865 | 39.7% | −15.0% |
| WhatsApp | 476,560 | 14.4% | 612,503 | 13.6% | +28.5% |

**The three decisions the pack gives the owner:**

1. Put the next rupee of stock and ads behind Online and Home & Kitchen. Online grew +186.3% between halves, Electronics added PKR 554,837, Home & Kitchen added PKR 534,492, and Store's share fell from 63.4% to 39.7%. Hold Online conversion at its December level of 5.0% and repeat the Home & Kitchen push every quarter.
2. Never let one channel be a single point of failure again. June cost PKR 228,625 of revenue in one month while Online conversion fell to 1.8% on 444 sessions, and July followed with 13 orders. The two months together cost roughly PKR 459,884 against a normal May. Keep a backup route for Online and a buffer of Electronics stock ordered before June.
3. Sell more of what keeps the rupee. Rebalance the mix toward Clothing and Home & Kitchen. Every PKR 100,000 shifted from Electronics to Clothing earns about PKR 19,891 more profit at the sample margins. Judge the next sale on margin, not just revenue.

## 12. Limitations & honest notes

I state these plainly. A pack that hides its limits is not worth trusting.

**The sample is synthetic, and the story is designed in.** Sutlej Store does not exist. I set the plan, the June and July demand multipliers, the channel weights, the category weights, and the conversion rates in `src/generate_data.py`, then generated lines until each month hit its mark. The checks prove the beats come out of the finished lines. They cannot prove the beats would appear in a real shop's year. The causes named in the README and data README — courier disruption in June, Electronics stockout in July, the Home & Kitchen push from August, the winter sale in December — are the generator's design notes. The pipeline itself never sees a cause. It sees lines, sessions, and targets. On a client pack, the owner supplies the causes. The pack supplies the numbers.

**Sessions are derived in the sample, measured in real life.** In the generator, sessions equal orders divided by a set conversion rate. So the June conversion fall is built in, then computed back out. On a client pack, sessions must come from the client's channel reports. If those reports are wrong, conversion is wrong, and no check here can catch it. The checks only prove conversion equals orders divided by the sessions given.

**The story templates assume this shape.** The numbers in every sentence are computed. The sentence frames are fixed. Cases where the frame can misread:

- The turning point is always the month two after the dip month. The code does not test whether that month actually turned. The sentence also says the growth category push started that month. Nothing in the data proves a push started. That is sample wording.
- The Situation sentence joins the month before the dip with the first-half close in one breath. In the sample that reads as May, then the half close. If the dip fell in a different month, that join would mislead.
- The Complication sentence compares the dip channel's revenue share with the previous month's share. In the sample Online's share rose in June, 18.4% to 24.3%, because Store revenue fell further. The sentence gives both shares without saying the share rose. A quick reader can take it as a fall.
- The finding sentence always opens with the busiest month not being the most profitable per rupee. It then says below or against the first month's margin, depending on the data. If the biggest month also had the best margin, the opening claim would be wrong while the numbers stayed right.
- The decisions assume a driver that grew, a dip that cost money, and a top-margin category worth pushing. On a flat or falling year, decision 1 would still say to put the next rupee behind the least-bad channel. The owner must read the figures, not just the headline.
- The PDF headings assume a slow start and a second-half resolution. The workbook Dashboard story and the chart titles name Sutlej Store. The JSON client label and seed note are fixed text. A client pack needs those labels changed. The numbers would already be the client's. The names would not.

**Targets in the sample are partly unreachable.** Revenue targets sit 3% above plan and behave well: 5 GREEN, 5 AMBER, 2 RED. But the orders target comes from an assumed PKR 9,500 basket, while the realised average order value is PKR 20,232. So orders targets run from 47 to 95 a month against actual orders of 13 to 52. The new-customer target is 28 every month against actual new customers of 2 to 21. Those two RAG columns are RED or near it all year by construction, not by performance. A client pack must set targets from the client's own basket and customer base.

**One year, monthly grain for the story.** The pack reads 12 months. It cannot see weekly patterns, pay-day effects, or a dip that starts and ends inside one month. Year-on-year rests on 12 prior-year totals with no lines behind them. There is no forecast, no confidence interval, and no seasonality model. Twelve points do not support one honestly.

**Returns are all-or-nothing.** A returned line earns nothing and its profit is removed in full. Partial returns, restocking fees, return shipping, and replacement sales are not modelled. The month a return lands in is the month the line was sold, because the data has no return date. December's 21.3% returns rate is therefore a statement about December's sold lines, not about goods that physically came back in December.

**Costs are line costs only.** Gross margin here is price minus product cost. Rent, wages, delivery, ads, payment fees, and shrinkage are not in the data, so they are not in the margin. The 23.01% is a gross margin, not a profit margin. Decision 3's PKR 19,891 shift value holds only if the shifted sales keep the same margins and cost nothing extra to win.

**Workbook limits.** Value cells are written at build time. Derived cells are live formulas, so editing a value moves the totals. But the ranges are fixed to the built rows, rows 2 to 13 for the 12 months. Adding a thirteenth month by typing it in does not extend the totals or the MAXIFS, MINIFS, and AGGREGATE ranges. Rebuild instead. The Dashboard story paragraph and decisions are static text from the build. They do not move if a value cell is edited. A category or channel with no sales in a month shows 0 in the workbook, and a missing prior-year month shows 0 with a blank year-on-year formula result.

**Database limits.** The summary tables are `CREATE TABLE AS` results with no primary keys. Foreign keys on `fact_sales` are declared but not enforced by the loader, because SQLite foreign key enforcement is off unless switched on. The checks prove no orphans in the sample. They do not make the database reject a bad future load. `dim_product.base_price_pkr` is an average realised price, and `dim_product.margin_pct` is a fixed category map with a computed fallback. Neither feeds the profit figures. A channel-month with sessions but no sales never reaches `channel_monthly`, so a true zero-conversion month is invisible rather than shown as 0%. A category with no sales in a month has no `category_monthly` row. The workbook fills that gap with 0.

**Loader limits.** The loader trusts the CSV shape. Column names must match the staging tables. Types are cast, not validated: a bad date or a text quantity would cast quietly or fail late, not with a clean named error. Duplicate sale lines are loaded as given. There is no deduplication, because a repeated line can be a real repeat sale. The loader deletes and rebuilds the whole database each run. That is right for a monthly pack. It is not an incremental warehouse.

**Generator limits.** The generator overwrites `data/raw/` without asking. Run it on a client folder and the client's files are gone. The customer pool is 600 IDs, of which 117 appear. The first-name and last-name lists in the generator are never used. Order counts and line counts come from the revenue target loop, so the sample's 387 orders and 655 lines are outcomes of the plan, not a brief the generator aimed at directly.

**Checks pin the sample.** Many checks name exact sample values: 655 lines, PKR 7,829,778, June dip, Online driver, December figures. On client data those fail until updated, even when the pack is correct. The independent recompute groups adapt to new data. The pinned groups do not. The suite also needs LibreOffice and poppler installed. Without them it fails. It does not skip. One check name is wrong in a small way: it calls the daily sales header 13 columns. The header has 12 columns, and the check compares the exact 12 names. The name is stale. The comparison is right.

**Power BI is documents, not a built file.** No .pbix ships. I did not build this model in Power BI Desktop, so the DAX is verified against the SQL figures by reading and by the verification table, not by running it in Power BI. Known gaps a builder will hit:

- The measures document says 10 measures. It contains 10 numbered measures plus 6 bonus measures, 16 in total. The build guide tells the builder to paste the 10, then the bonus set.
- The year-on-year DAX joins the date table's month text, for example 2026-12, to the prior-year table's month text, 2025-12. Those never match, so that measure would return blank as written. It needs a prior-year month key, subtracting one year before the join.
- Target Revenue sums the whole targets table. Under a single-month slicer it still sums all 12 months unless the builder adds a TREATAS join on month, as the model document describes but the measure itself does not do. Revenue vs Target % and Revenue RAG inherit that.
- Channel Conversion % divides filtered orders by sessions joined on month and channel. Under a category slicer, orders shrink but sessions do not, so conversion reads low. That is a modelling choice to know about, not a number to quote blindly.
- Online Share % names the Online channel in the measure. A client whose driver channel is different needs the measure renamed and repointed.
- The build guide loads `daily_sales.csv` as the fact table. That file has no month column, no gross profit column, and no customer or product keys. The model document expects month and gross profit on the fact table. The builder must add those as calculated columns. The guide's calculated column step lists is_kept, net_amount, net_profit, and half. It does not list month or gross profit. net_profit also reads gross_profit_pkr, which the CSV does not carry. So the guide as written needs those two columns added before the measures will work.
- The date table is fixed to 365 days of 2026, and the half column splits on calendar month. The Python pipeline splits on the middle month of whatever months are present. On a clean January to December year they agree. On any other window they can differ.

**What I would do next on a real engagement.** Take the client's sales export, sessions, targets, and prior-year totals. Change the labels. Set targets from their basket and base. Read every story sentence against their numbers before sending. Update the pinned checks. Build the Power BI file with them once, fixing the year-on-year and target measures, so the verification table is proven in their tenant. Then hand over the repo and the guide.

## 13. File structure

Every file in the project, one line each. The database is the only local-only file. Everything else listed here is in the repo.

```
p32-data-visualisation-storytelling-pack/
├── DOCUMENTATION.md                 This document.
├── README.md                        The pack summary: story, numbers, reproduce steps.
├── PACKAGE-NOTE.md                  How I sell this as a service: offer and tiers.
├── LICENSE                          Licence file.
├── requirements.txt                 Pinned openpyxl, reportlab, matplotlib.
├── .gitignore                       Excludes *.db, recalc scratch, __pycache__.
├── data/
│   ├── README.md                    Data dictionary and the plan behind the numbers.
│   ├── schema.sql                   Staging tables plus star schema.
│   ├── raw/
│   │   ├── daily_sales.csv          655 SAMPLE sale lines, Jan–Dec 2026.
│   │   ├── monthly_targets.csv      12 rows: the management plan.
│   │   ├── monthly_prior_year.csv   12 rows: 2025 monthly totals for YoY.
│   │   ├── monthly_channels.csv     36 rows: sessions per channel per month.
│   │   └── data_manifest.json       Seed, plan, and totals the checks verify.
│   └── processed/
│       └── sutlej.db                Built SQLite database. Local only, not committed.
├── sql/
│   ├── 01_monthly_kpi.sql           Builds monthly_kpi. Defines every KPI.
│   ├── 02_growth.sql                Month-on-month and year-on-year growth query.
│   ├── 03_target_variance.sql       Actual vs target, variance %, RAG query.
│   ├── 04_category_mix.sql          Builds category_monthly. Prints annual mix.
│   └── 05_channel_story.sql         Builds channel_monthly. Prints halves table.
├── src/
│   ├── generate_data.py             Generates the SAMPLE files. Seed 32.
│   ├── load_data.py                 Loads CSVs into SQLite. Builds KPI tables.
│   ├── analyze.py                   Headline numbers, story, decisions -> summary.json.
│   ├── build_charts.py              Renders the 4 PNG charts.
│   ├── build_workbook.py            Builds the 5-sheet live-formula workbook.
│   ├── build_report.py              Builds the 3-page narrative PDF.
│   └── checks.py                    Verification suite. 685 checks.
├── outputs/
│   ├── storytelling_pack_SAMPLE.pdf         The 3-page narrative report.
│   ├── storytelling_dashboard_SAMPLE.xlsx   The 5-sheet Excel dashboard.
│   ├── summary.json                         Headline numbers, story, decisions.
│   ├── monthly_revenue_trend.png            Revenue vs target, dip annotated.
│   ├── category_revenue_vs_margin.png       Category revenue bars, margin markers.
│   ├── channel_share_conversion.png         Channel share stack, conversion line.
│   └── top5_before_after.png                Top 5 products, H1 against H2.
└── powerbi/
    ├── model.md                     Star-lite model: tables, grain, relationships.
    ├── dax_measures.md              10 numbered + 6 bonus DAX measures, verification table.
    └── build_guide.md               Step-by-step Power BI build and refresh guide.
```

That is the whole project. The story is computed from the lines, the numbers agree in every form they appear, the checks prove it, and the limits above are the honest edge of what this pack claims.
