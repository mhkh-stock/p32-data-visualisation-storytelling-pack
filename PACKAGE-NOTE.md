# P32 — Package Note (Fiverr-ready)

**Gig title:** I will turn your sales data into a story — dashboard and narrative report with three decisions

**What the client gets:** a dashboard and a narrative report that
turn their numbers into decisions — the year's story in five beats
(Situation, Complication, Turning point, Resolution, the finding
that changes the plan), four charts (monthly trend with the dip and
the recovery annotated, category revenue vs margin, channel share +
conversion, top-5 products before/after), and three decisions, each
with the figures that justify it. Under it: a SQLite star-schema
database built from their daily sales lines (plus their channel
sessions, so conversion is computed, not typed), the SQL that
defines every KPI and every story rule (monthly KPI table, MoM/YoY
growth, target variance with RAG, category mix, channel story),
a live-formula Excel dashboard workbook (Dashboard with MAXIFS /
MINIFS / AGGREGATE lookups + embedded charts, monthly detail,
category & margin, channels, data dictionary), a 3-page report PDF
they can print or forward, and a Power BI model doc with 10 DAX
measures and a step-by-step build guide so the story refreshes
itself every month. Delivered as a GitHub repo they can re-run
themselves on the next month's sales.

**Honest note (in the repo, stated plainly):** this is a sample
delivery on synthetic data — a fictional general store in Multan,
655 sale lines, 387 orders, 117 customers, Jan–Dec 2026, annual
net revenue PKR 7,829,778 at 23.0% gross margin. The skill and the
method are real, the business is not. The story is not asserted —
each beat is a computed fact: the dip is the largest month-on-month
fall (June, −32.3%), the recovery driver is the channel with the
largest H2−H1 growth (Online, +186.3%), and the finding is the
top-revenue category's margin against the top-margin category's
share (Electronics 58.4% of revenue at 18.1% margin vs Clothing at
38.0%). The pack never invents a sale, a session or a customer — a
missing month is shown as missing, not filled — and the December
figures are reported honestly even when they are awkward (the
biggest month missed its target by PKR 95, and returns ran at
21.3% on six lines, four of them big-ticket Electronics).

## Tiers (Hashir's band)

| Tier | Price | Delivery | Includes |
|---|---|---|---|
| Basic | $20 | 2 days | The story in one page: the five-beat narrative for their year (or latest 12 months) with the three decisions, as a live-formula Excel dashboard + the 3-page report PDF |
| Standard | $65 | 4 days | Everything in Basic + the SQLite database built from their daily sales lines and channel sessions (star schema), the SQL query pack (monthly KPI table, MoM/YoY growth, target variance with RAG, category mix, channel story with conversion), the full workbook (Dashboard + monthly detail + category & margin + channels + data dictionary), the four charts, the data-quality checks as code |
| Premium | $140 | 6 days | Everything in Standard + the Power BI build (model doc, 10 DAX measures with a verification table, step-by-step build guide so the story refreshes monthly), a second month's story pack after they send the next month's sales — to show the story updating, 1 revision round |

**What's NOT included:** the client's sales data itself (this
service builds the pack from the sales export and channel sessions
they share — a sample month's file is enough to start); a live
Power BI Service workspace or scheduled refresh setup on their
tenant (this service gives them the model, measures and guide —
publishing under their own account is a separate setup step);
changing their targets for them (this service shows actual vs the
targets they set and says plainly when a target does not fit the
mix — setting new targets is their call); accounting or tax advice
(this service reports revenue, margin and returns as the sales
lines state them — the books stay with their accountant).

**Delivery time note:** counts from the day the client shares the
sales export (or a sample of it), their channel sessions and their
monthly targets, not from order placement.

**Proof this service works:** this repo's SAMPLE — 655 sale lines,
387 orders, 117 customers, Jan–Dec 2026, net revenue
PKR 7,829,778 (gross PKR 8,276,689 − returns PKR 446,911),
gross profit PKR 1,801,749 at 23.01% margin, December
PKR 906,305 (the year's biggest month, +5.1% MoM, +15.1% YoY,
missed its target by PKR 95), weakest January PKR 430,991,
June dip −32.3% MoM with Online conversion at 1.8% on 444 sessions,
July with only 13 orders (the year's fewest), H2 PKR 4,510,857 vs
H1 PKR 3,318,921 (+35.9%), Online PKR 736,707 → PKR 2,109,489
(+186.3%, share 22.2% → 46.8%), Electronics 58.4% of revenue at
18.1% margin against Clothing at 38.0%, revenue RAG 5 green / 5
amber / 2 red over the year, repeat rate climbed from 0% to 61%,
a verified 3-page narrative PDF, a workbook whose formulas were
recalculated in LibreOffice with zero error values (including the
MAXIFS/MINIFS/AGGREGATE lookups), 10 DAX measures with a
verification table, and a full verification suite passing — plus
three decisions the owner can act on, each with its numbers.
