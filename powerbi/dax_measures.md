# P32 — DAX measures: Sutlej Store Storytelling Pack (SAMPLE)

10 measures. Every one is written against the model in `model.md`
and verified against the SQL in `sql/` — the numbers in Power BI
must match `outputs/summary.json` to the rupee. Paste them into
**Modeling → New measure** in the table named in brackets.

## Revenue and profit

```dax
-- 1. Total Revenue [fact_sales] — NET revenue: returned lines earn nothing
Total Revenue =
SUMX (
    fact_sales,
    IF ( fact_sales[returned] = 0, fact_sales[line_amount_pkr], 0 )
)

-- 2. Gross Sales [fact_sales] — before returns, so the owner sees both
Gross Sales = SUM ( fact_sales[line_amount_pkr] )

-- 3. Returns Amount [fact_sales]
Returns Amount =
SUMX (
    fact_sales,
    IF ( fact_sales[returned] = 1, fact_sales[line_amount_pkr], 0 )
)

-- 4. Returns Rate % [fact_sales]
Returns Rate % =
DIVIDE ( [Returns Amount], [Gross Sales] )

-- 5. Gross Profit [fact_sales] — kept lines only
Gross Profit =
SUMX (
    fact_sales,
    IF ( fact_sales[returned] = 0, fact_sales[gross_profit_pkr], 0 )
)

-- 6. Gross Margin % [fact_sales]
Gross Margin % = DIVIDE ( [Gross Profit], [Total Revenue] )
```

## Orders and customers

```dax
-- 7. Total Orders [fact_sales]
Total Orders = DISTINCTCOUNT ( fact_sales[order_id] )

-- 8. Average Order Value [fact_sales]
Average Order Value = DIVIDE ( [Total Revenue], [Total Orders] )
```

## Channels — the story measures

```dax
-- 9. Online Share % [fact_sales] — Online's share of net revenue
Online Share % =
DIVIDE (
    CALCULATE (
        [Total Revenue],
        fact_sales[channel] = "Online"
    ),
    [Total Revenue]
)

-- 10. Channel Conversion % [fact_sales] — orders / sessions, by channel
-- Sessions live in monthly_channels (month + channel grain), joined
-- with TREATAS so the measure works under any month/channel slicer.
Channel Conversion % =
VAR ChannelOrders = [Total Orders]
VAR ChannelSessions =
    CALCULATE (
        SUM ( monthly_channels[sessions] ),
        TREATAS (
            VALUES ( fact_sales[month] ),
            monthly_channels[month]
        ),
        TREATAS (
            VALUES ( fact_sales[channel] ),
            monthly_channels[channel]
        )
    )
RETURN
    DIVIDE ( ChannelOrders, ChannelSessions )
```

## Growth and targets (bonus measures, used by the story page)

```dax
-- Revenue MoM % [fact_sales]
Revenue MoM % =
VAR CurrentMonth = [Total Revenue]
VAR PreviousMonth =
    CALCULATE (
        [Total Revenue],
        PREVIOUSMONTH ( dim_date[date] )
    )
RETURN
    DIVIDE ( CurrentMonth - PreviousMonth, PreviousMonth )

-- Revenue YoY % [fact_sales] — 2025 monthly totals table
Revenue YoY % =
VAR CurrentMonth = [Total Revenue]
VAR PriorYearRevenue =
    CALCULATE (
        SUM ( monthly_prior_year[revenue_pkr] ),
        TREATAS (
            VALUES ( dim_date[month] ),
            monthly_prior_year[month]
        )
    )
RETURN
    DIVIDE ( CurrentMonth - PriorYearRevenue, PriorYearRevenue )

-- Target Revenue [monthly_targets]
Target Revenue = SUM ( monthly_targets[revenue_target_pkr] )

-- Revenue vs Target % [fact_sales]
Revenue vs Target % =
DIVIDE ( [Total Revenue] - [Target Revenue], [Target Revenue] )

-- Revenue RAG [fact_sales] — the pack's rule, as a measure
Revenue RAG =
VAR Ratio = DIVIDE ( [Total Revenue], [Target Revenue] )
RETURN
    SWITCH (
        TRUE (),
        Ratio >= 1, "GREEN",
        Ratio >= 0.95, "AMBER",
        "RED"
    )

-- H2 vs H1 Revenue Growth % [fact_sales] — the recovery, as a measure
H2 vs H1 Revenue Growth % =
VAR H1Revenue =
    CALCULATE ( [Total Revenue], fact_sales[half] = "H1" )
VAR H2Revenue =
    CALCULATE ( [Total Revenue], fact_sales[half] = "H2" )
RETURN
    DIVIDE ( H2Revenue - H1Revenue, H1Revenue )
```

## Verification table (check these after building)

| Measure | December 2026 | Year 2026 |
|---|---|---|
| Total Revenue | PKR 906,305 | PKR 7,829,778 |
| Gross Sales | PKR 1,151,246 | PKR 8,276,689 |
| Returns Amount | PKR 244,941 | PKR 446,911 |
| Returns Rate % | 21.3% | 5.4% |
| Gross Profit | PKR 201,332 | PKR 1,801,749 |
| Gross Margin % | 22.2% | 23.0% |
| Total Orders | 35 | 387 |
| Average Order Value | PKR 25,894 | PKR 20,232 |
| Online Share % | 48.7% | 36.4% |
| Channel Conversion % (Online) | 5.0% | 4.0% |
| Revenue MoM % | +5.1% | — |
| Revenue YoY % | +15.1% | — |
| Revenue vs Target % | −0.0% | — |

And the three story numbers the page is built around — check these
too, they are the whole point of the pack:

| Story check | Value |
|---|---|
| June 2026 revenue MoM % | −32.3% (PKR 707,366 → PKR 478,741) |
| June 2026 Online conversion % | 1.8% on 444 sessions (May: 4.1%) |
| Online revenue H1 → H2 | PKR 736,707 → PKR 2,109,489 (+186.3%) |
| Online share H1 → H2 | 22.2% → 46.8% |
| Electronics share / margin | 58.4% of revenue at 18.1% margin |
| Clothing share / margin | 7.7% of revenue at 38.0% margin |
| December vs target | PKR 906,305 vs PKR 906,400 — missed by PKR 95 |

If any of these differ, the model is wrong — check the `returned`
filter first (it is the most common mistake: a measure that sums
`line_amount_pkr` without excluding returned lines overstates
December revenue by PKR 244,941 and the year by PKR 446,911), then
the channel join (a conversion measure that divides by the wrong
sessions table reads 100% in June instead of 1.8%).
