# P32 — Power BI model: Sutlej Store Storytelling Pack (SAMPLE)

The same story as the Excel dashboard, rebuilt as a Power BI model
so the owner can filter by month, category and channel and the pack
refreshes itself. The model is a star-lite schema on the SQLite
database (`data/processed/sutlej.db` — or the CSVs in `data/raw/`
via Power Query; both routes are in the build guide). No .pbix is
shipped — the client builds it from their own data following the
guide, so the file they keep is theirs, not a black box.

## Tables and grain

| Table | Grain | Rows (SAMPLE) | Source |
|---|---|---|---|
| `fact_sales` | one row per sale line | 655 | `data/raw/daily_sales.csv` |
| `dim_product` | one row per product | 25 | `data/raw/daily_sales.csv` (distinct product + category) |
| `dim_customer` | one row per customer | 117 | `data/raw/daily_sales.csv` (first order per customer) |
| `monthly_targets` | one row per month | 12 | `data/raw/monthly_targets.csv` |
| `monthly_prior_year` | one row per month (2025) | 12 | `data/raw/monthly_prior_year.csv` |
| `monthly_channels` | one row per channel per month | 36 | `data/raw/monthly_channels.csv` |
| `dim_date` | one row per day | 365 | generated in Power Query (see build guide) |

## Relationships (all single-direction, one-to-many)

```
dim_product  1 ──<  fact_sales  >── 1  dim_customer
dim_date     1 ──<  fact_sales
monthly_targets (month)  1 ──<  fact_sales (month)   — inactive, used by
                                                       the vs-target measures
                                                       via TREATAS
monthly_channels (month + channel)  1 ──<  fact_sales (month + channel)
                                                       — inactive, used by the
                                                       conversion measure
monthly_prior_year — NOT related; YoY reads it by month key in DAX
```

`fact_sales` carries `month` (YYYY-MM) as a text column so the
targets table can join on it without a date table. The date table
relates on `fact_sales[sale_date]` for day-level filtering. The
channels table joins on month + channel so conversion (orders ÷
sessions) is a measure, never a typed number.

## Columns on fact_sales

| Column | Type | Notes |
|---|---|---|
| `order_id` | text | 387 distinct orders |
| `sale_date` | date | Jan–Dec 2026 |
| `month` | text (YYYY-MM) | join key to targets |
| `customer_key` / `product_key` | integer | FKs |
| `channel` | text | Store / Online / WhatsApp |
| `qty` | integer | |
| `unit_price_pkr` / `unit_cost_pkr` | decimal | |
| `line_amount_pkr` | decimal | qty × unit_price |
| `gross_profit_pkr` | decimal | (price − cost) × qty, kept lines only in measures |
| `returned` | 0 / 1 | 1 = returned in full |

## Calculated columns (in the model, not in the source)

- `fact_sales[is_kept] = IF(fact_sales[returned] = 0, 1, 0)`
- `fact_sales[net_amount] = IF(fact_sales[returned] = 0, fact_sales[line_amount_pkr], 0)`
- `fact_sales[net_profit] = IF(fact_sales[returned] = 0, fact_sales[gross_profit_pkr], 0)`
- `fact_sales[half] = IF(MONTH(fact_sales[sale_date]) < 7, "H1", "H2")`
- `dim_date[month] = FORMAT(dim_date[date], "yyyy-MM")`
- `dim_date[month_name] = FORMAT(dim_date[date], "mmm yyyy")`

## Design choices (and why)

- **Net revenue is a measure, not a column.** The rule "returned
  lines earn nothing" lives in one place (`Total Revenue`), so a
  filter can never silently count a returned refrigerator as a sale.
  December proves why: 6 lines came back, PKR 244,941 — 21.3% of
  the month's gross — and 4 of them were big-ticket Electronics.
- **Targets are a table, not typed numbers.** The owner changes a
  target in the CSV / SharePoint list and the pack re-reads it.
  December missed its target by PKR 95 (PKR 906,305 vs PKR 906,400)
  — a target table shows that honestly; a typed number hides it.
- **Sessions are a table, not a column.** Conversion needs a
  denominator the fact table does not have (sessions, not orders),
  so `monthly_channels` holds sessions and the conversion measure
  joins it by month + channel. That is also what makes the June
  story visible: sessions peaked at 444 while conversion fell from
  4.1% to 1.8%.
- **The story is a H1/H2 comparison, not a single chart.** The
  recovery driver (Online +186.3% H1→H2) and the counter-intuitive
  finding (Electronics 58.4% of revenue at 18.1% margin) are both
  half-over-half facts, so the model keeps a `half` column and the
  report page has H1 and H2 cards side by side.
- **No bidirectional filters.** The targets and channels tables are
  joined with `TREATAS` inside the measures, so a month slicer never
  double-counts targets or sessions through the fact table.
- **Prior year is a separate table.** 2025 has monthly totals only
  (no daily lines), so it cannot sit in the fact table — YoY reads
  it by month key.
