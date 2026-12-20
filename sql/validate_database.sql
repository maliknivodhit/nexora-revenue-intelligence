-- NEXORA read-only validation queries.
-- These statements do not create, update, or delete database objects or records.

SELECT COUNT(*) AS total_opportunities
FROM sales_opportunities;

SELECT deal_stage, COUNT(*) AS opportunities
FROM sales_opportunities
GROUP BY deal_stage
ORDER BY deal_stage;

SELECT
    COUNT(*) FILTER (WHERE deal_stage = 'Won') AS won_opportunities,
    COUNT(*) FILTER (WHERE deal_stage = 'Lost') AS lost_opportunities,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE deal_stage = 'Won') /
        NULLIF(COUNT(*) FILTER (WHERE deal_stage IN ('Won', 'Lost')), 0),
        2
    ) AS closed_deal_win_rate_pct,
    COALESCE(SUM(close_value) FILTER (WHERE deal_stage = 'Won'), 0) AS won_revenue_source_units
FROM sales_opportunities;

SELECT COUNT(*) AS accounts
FROM accounts;

SELECT COUNT(*) AS products
FROM products;

SELECT COUNT(*) AS sales_representatives
FROM sales_teams;
