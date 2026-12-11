-- P32 — 05_channel_story.sql: the channel story, per month and
-- first half vs second half. Builds channel_monthly (the workbook's
-- Channels sheet reads it) and prints the queries the narrative is
-- built from. Conversion % = orders / sessions, computed here from
-- the loaded lines and the sessions table — never typed.
-- The story rules read these tables: the dip is the largest
-- month-on-month fall and the recovery driver is the channel with
-- the largest second-half minus first-half revenue growth. A
-- channel with sale lines but no sessions row is kept (sessions
-- and conversion show as NULL) — never silently dropped.

DROP TABLE IF EXISTS channel_monthly;

CREATE TABLE channel_monthly AS
SELECT
    f.month,
    f.channel,
    COUNT(DISTINCT f.order_id) AS orders,
    COUNT(*) AS sale_lines,
    ROUND(SUM(CASE WHEN f.returned = 0 THEN f.line_amount_pkr ELSE 0 END), 2)
        AS net_revenue_pkr,
    ROUND(100.0 * SUM(CASE WHEN f.returned = 0 THEN f.line_amount_pkr ELSE 0 END)
          / (SELECT net_revenue_pkr FROM monthly_kpi k
             WHERE k.month = f.month), 2) AS share_pct,
    mc.sessions,
    ROUND(100.0 * COUNT(DISTINCT f.order_id) / NULLIF(mc.sessions, 0), 2)
        AS conversion_pct
FROM fact_sales f
LEFT JOIN monthly_channels mc
    ON mc.month = f.month AND mc.channel = f.channel
GROUP BY f.month, f.channel
ORDER BY f.month, net_revenue_pkr DESC;

-- monthly channel share (one row per month per channel)
SELECT month, channel, orders, net_revenue_pkr, share_pct,
       sessions, conversion_pct
FROM channel_monthly
ORDER BY month, net_revenue_pkr DESC;

-- first half vs second half, by channel: the recovery driver
WITH half_totals AS (
    SELECT
        CASE WHEN month < (SELECT month FROM monthly_kpi ORDER BY month LIMIT 1 OFFSET (SELECT COUNT(*) / 2 FROM monthly_kpi)) THEN 'H1' ELSE 'H2' END AS half,
        SUM(net_revenue_pkr) AS half_revenue
    FROM monthly_kpi
    GROUP BY half
)
SELECT
    CASE WHEN c.month < (SELECT month FROM monthly_kpi ORDER BY month LIMIT 1 OFFSET (SELECT COUNT(*) / 2 FROM monthly_kpi)) THEN 'H1 (Jan–Jun)'
         ELSE 'H2 (Jul–Dec)' END AS half,
    c.channel,
    SUM(c.orders) AS orders,
    ROUND(SUM(c.net_revenue_pkr), 2) AS net_revenue_pkr,
    ROUND(100.0 * SUM(c.net_revenue_pkr) / h.half_revenue, 2) AS share_pct,
    SUM(c.sessions) AS sessions,
    ROUND(100.0 * SUM(c.orders) / NULLIF(SUM(c.sessions), 0), 2)
        AS conversion_pct
FROM channel_monthly c
JOIN half_totals h
    ON h.half = CASE WHEN c.month < (SELECT month FROM monthly_kpi ORDER BY month LIMIT 1 OFFSET (SELECT COUNT(*) / 2 FROM monthly_kpi)) THEN 'H1' ELSE 'H2' END
GROUP BY half, c.channel
ORDER BY half, net_revenue_pkr DESC;

-- channel detail around the dip is read from channel_monthly by
-- src/analyze.py (dip month = largest month-on-month revenue fall)
SELECT month, channel, orders, net_revenue_pkr, conversion_pct
FROM channel_monthly
ORDER BY month, net_revenue_pkr DESC;
