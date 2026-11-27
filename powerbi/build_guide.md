# P32 — Power BI build guide: Sutlej Store Storytelling Pack (SAMPLE)

Build time: about 15 minutes of clicking, plus the story page.
You need Power BI Desktop (free) and this repo. No .pbix is shipped
— the client builds it from their own data following these steps,
so the file they keep is theirs, not a black box.

## 1. Get the data in (5 minutes)

1. **Get Data → Text/CSV** → `data/raw/daily_sales.csv`.
   In Power Query: set `sale_date` to Date, `qty` to Whole Number,
   `unit_price_pkr` / `unit_cost_pkr` / `line_amount_pkr` to Decimal,
   `returned` to Whole Number. Name the query `fact_sales`.
2. **Get Data → Text/CSV** → `data/raw/monthly_targets.csv`.
   Set the target columns to Decimal / Whole Number as named.
   Name it `monthly_targets`.
3. **Get Data → Text/CSV** → `data/raw/monthly_prior_year.csv`.
   Name it `monthly_prior_year`.
4. **Get Data → Text/CSV** → `data/raw/monthly_channels.csv`.
   Set `sessions` to Whole Number. Name it `monthly_channels` —
   this is the table the conversion measure reads.
5. **Reference `fact_sales`** twice to make the dimensions:
   - `dim_product`: keep `product`, `category`; remove duplicates;
     add `margin_pct` by category (Groceries 0.22, Electronics 0.18,
     Home & Kitchen 0.30, Clothing 0.38, Beauty & Care 0.32).
   - `dim_customer`: group by `customer_id`, take the minimum
     `sale_date` as `first_order_date` and minimum `order_id` as
     `first_order_id`.
6. **Date table** — in Power Query, blank query:
   `= List.Dates(#date(2026,1,1), 365, #duration(1,0,0,0))`,
   convert to table, rename column `date`, add `month` =
   `Date.ToText([date], "yyyy-MM")` and `month_name` =
   `Date.ToText([date], "mmm yyyy")`. Mark it as a date table
   (**Table tools → Mark as date table**, column `date`).
7. Close & Apply.

## 2. Model it (3 minutes)

1. **Model view** — create the relationships in `model.md`:
   `dim_product[product]` → `fact_sales[product]` (1:*),
   `dim_customer[customer_id]` → `fact_sales[customer_id]` (1:*),
   `dim_date[date]` → `fact_sales[sale_date]` (1:*).
   All single-direction. Leave `monthly_targets`,
   `monthly_prior_year` and `monthly_channels` unconnected (the
   measures join them with `TREATAS`).
2. Add the calculated columns from `model.md` to `fact_sales`
   (`is_kept`, `net_amount`, `net_profit`, `half`) and to `dim_date`.
3. Hide the helper columns (`is_kept`, `net_amount`, `net_profit`,
   `month` on the fact table) so the field list stays clean.

## 3. Write the measures (3 minutes)

Paste the 10 measures from `dax_measures.md` into the tables named
there, then the bonus growth/target measures. Then check the
verification table in that file — December 2026 must read
PKR 906,305 revenue, 22.2% margin, 21.3% returns, Online share
48.7%, Online conversion 5.0%. If revenue reads PKR 1,151,246
instead, a measure is summing `line_amount_pkr` without excluding
returned lines — fix it before building any visual. Then check the
three story numbers: June MoM −32.3%, June Online conversion 1.8%,
Online H1→H2 +186.3%.

## 4. Build the story page (4 minutes)

One page, portrait, the same layout as
`outputs/storytelling_pack_SAMPLE.pdf`:

1. **Headline cards (top):** six cards — Annual net revenue,
   Best month, Weakest month, The dip, Recovery driver, Biggest
   category. Each card: the measure and the "what it means" line
   from the PDF's headline table.
2. **Trend (middle top):** clustered column chart,
   `dim_date[month_name]` on the axis, `Total Revenue` as columns,
   `Target Revenue` as a line. Colour June's column red and
   August–December teal (see
   `outputs/monthly_revenue_trend.png` for the target look).
3. **Channel share + conversion (middle):** 100% stacked column
   chart, `dim_date[month_name]` on the axis, `Total Revenue` by
   `channel` as the stack, with `Channel Conversion %` filtered to
   Online as a line on the second axis (see
   `outputs/channel_share_conversion.png`).
4. **Category revenue vs margin (middle):** bar chart of `Total
   Revenue` by category with `Gross Margin %` as markers on the
   second axis (see `outputs/category_revenue_vs_margin.png`).
   The point of the visual is the gap: Electronics longest bar,
   lowest margin.
5. **Top 5 before/after (bottom):** clustered column chart, top 5
   products by annual revenue, `half` as the legend (see
   `outputs/top5_before_after.png`). Note the honest exception in
   the annotation: LED TV fell in H2 — the July stockout.
6. **Narrative (bottom):** a text box with the story in five beats
   — Situation, Complication, Turning point, Resolution, the
   finding — copied from the PDF (numbers first, then the "why"),
   and the three decisions with their numbers. The narrative is
   the part the client reads; the charts are the proof.
7. **Slicers (left edge):** Month (single-select, defaults to
   December), Category, Channel. The headline cards respond to all
   three; the trend chart ignores Category/Channel (set its
   interactions to None) so the year trend never silently shrinks.

## 5. Publish and refresh

- **Publish** to the Power BI Service workspace the owner uses.
- **Refresh:** the model reads the four CSVs. For a real client,
  point Power Query at their sales export / SharePoint folder
  instead and schedule a monthly refresh on the 2nd working day —
  the story pack is due the same week the month closes.
- **Targets and sessions:** the owner edits
  `monthly_targets.csv` and `monthly_channels.csv` (or the
  SharePoint lists) — no DAX changes needed when a target moves
  or a channel's traffic changes.

## Preview charts

The four PNGs in `outputs/` are matplotlib renders of the same
charts, built from the same database — what the Power BI page
should look like when it is done:

| File | Chart |
|---|---|
| `outputs/monthly_revenue_trend.png` | Monthly revenue vs target, dip + recovery annotated |
| `outputs/category_revenue_vs_margin.png` | Revenue bars + margin markers — the counter-intuitive finding |
| `outputs/channel_share_conversion.png` | Channel share (stacked) + Online conversion % |
| `outputs/top5_before_after.png` | Top 5 products, first half vs second half |
