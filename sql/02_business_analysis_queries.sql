-- Zippto Night Owl: SQL Business Analysis Queries
-- Run after importing order_margin and the supporting CSV tables.
-- MySQL 8.0+

USE zippto_night_owl;

-- 1. Overall order and status profile
SELECT
    status,
    COUNT(*) AS order_rows,
    ROUND(SUM(gmv), 2) AS total_gmv,
    ROUND(AVG(gmv), 2) AS average_gmv,
    ROUND(SUM(net_revenue), 2) AS net_revenue,
    ROUND(SUM(contribution_margin), 2) AS contribution_margin
FROM order_margin
GROUP BY status
ORDER BY order_rows DESC;

-- 2. City-wise delivered-order profitability
SELECT
    city,
    COUNT(*) AS delivered_orders,
    ROUND(SUM(gmv), 2) AS gmv,
    ROUND(SUM(net_revenue), 2) AS net_revenue,
    ROUND(SUM(rider_cost), 2) AS rider_cost,
    ROUND(SUM(packaging_cost), 2) AS packaging_cost,
    ROUND(SUM(store_cost), 2) AS allocated_store_cost,
    ROUND(SUM(contribution_margin), 2) AS contribution_margin,
    ROUND(AVG(contribution_margin), 2) AS margin_per_order
FROM order_margin
WHERE status = 'DELIVERED'
GROUP BY city
ORDER BY contribution_margin DESC;

-- 3. Hour-wise night profitability (00:00-03:59), delivered orders only
SELECT
    order_hour,
    COUNT(*) AS delivered_orders,
    ROUND(SUM(net_revenue), 2) AS net_revenue,
    ROUND(SUM(rider_cost), 2) AS rider_cost,
    ROUND(SUM(packaging_cost), 2) AS packaging_cost,
    ROUND(SUM(store_cost), 2) AS allocated_store_cost,
    ROUND(SUM(contribution_margin), 2) AS contribution_margin,
    ROUND(AVG(contribution_margin), 2) AS margin_per_order
FROM order_margin
WHERE status = 'DELIVERED'
  AND order_hour BETWEEN 0 AND 3
GROUP BY order_hour
ORDER BY order_hour;

-- 4. City x hour night profitability
SELECT
    city,
    order_hour,
    COUNT(*) AS delivered_orders,
    ROUND(SUM(contribution_margin), 2) AS total_contribution_margin,
    ROUND(AVG(contribution_margin), 2) AS margin_per_order
FROM order_margin
WHERE status = 'DELIVERED'
  AND order_hour BETWEEN 0 AND 3
GROUP BY city, order_hour
ORDER BY city, order_hour;

-- 5. Refund and cancellation profile
SELECT
    status,
    COUNT(*) AS order_rows,
    ROUND(SUM(gmv), 2) AS gmv_adjustment,
    ROUND(SUM(net_revenue), 2) AS net_revenue_adjustment,
    ROUND(SUM(contribution_margin), 2) AS recorded_margin
FROM order_margin
WHERE status IN ('REFUNDED', 'CANCELLED')
GROUP BY status;

-- 6. Delivery performance by city
SELECT
    city,
    COUNT(*) AS delivered_orders,
    ROUND(AVG(delivered_minutes), 2) AS avg_delivery_minutes,
    ROUND(AVG(
        CASE WHEN delivered_minutes <= promised_minutes THEN 1.0 ELSE 0.0 END
    ) * 100, 2) AS on_time_delivery_pct
FROM order_margin
WHERE status = 'DELIVERED'
  AND delivered_minutes IS NOT NULL
  AND promised_minutes IS NOT NULL
GROUP BY city
ORDER BY on_time_delivery_pct DESC;

-- 7. Customer repeat-order behaviour (delivered orders)
WITH customer_orders AS (
    SELECT customer_id, COUNT(*) AS delivered_orders
    FROM order_margin
    WHERE status = 'DELIVERED'
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS customers_with_delivered_orders,
    SUM(delivered_orders >= 2) AS repeat_customers,
    ROUND(100.0 * SUM(delivered_orders >= 2) / COUNT(*), 2) AS repeat_customer_pct,
    ROUND(AVG(delivered_orders), 3) AS avg_delivered_orders_per_customer
FROM customer_orders;

-- 8. Experiment summary: delivered night orders after assignment.
-- This query measures order frequency and AOV among customers with orders.
-- It is not a replacement for the project's customer-level Welch tests.
SELECT
    a.experiment_group,
    COUNT(*) AS delivered_night_orders,
    COUNT(DISTINCT o.customer_id) AS customers_with_delivered_night_orders,
    ROUND(COUNT(*) / COUNT(DISTINCT a.customer_id), 4) AS orders_per_assigned_user,
    ROUND(AVG(o.gmv), 2) AS average_order_value,
    ROUND(AVG(o.delivery_fee), 2) AS average_delivery_fee
FROM experiment_assignment a
LEFT JOIN order_margin o
    ON o.customer_id = a.customer_id
   AND o.status = 'DELIVERED'
   AND o.order_hour BETWEEN 0 AND 3
   AND o.created_at_ist >= a.assigned_at
   AND o.created_at_ist >= '2026-09-28 00:00:00'
   AND o.created_at_ist <  '2026-11-24 00:00:00'
GROUP BY a.experiment_group
ORDER BY a.experiment_group;

-- 9. Daily night delivered-order trend
SELECT
    order_date,
    city,
    COUNT(*) AS delivered_night_orders,
    ROUND(SUM(contribution_margin), 2) AS contribution_margin
FROM order_margin
WHERE status = 'DELIVERED'
  AND order_hour BETWEEN 0 AND 3
  AND order_date >= '2026-09-28'
  AND order_date < '2026-11-24'
GROUP BY order_date, city
ORDER BY order_date, city;

-- 10. Q12: Night delivered orders per assigned user
SELECT
    a.experiment_group,
    COUNT(DISTINCT a.customer_id) AS assigned_users,
    COUNT(o.order_id) AS night_orders_delivered,
    ROUND(
        COUNT(o.order_id) / COUNT(DISTINCT a.customer_id), 8
    ) AS night_orders_per_assigned_user
FROM experiment_assignment a
LEFT JOIN order_margin o
    ON o.customer_id = a.customer_id
   AND o.status = 'DELIVERED'
   AND o.order_hour BETWEEN 0 AND 3
   AND o.created_at_ist >= a.assigned_at
   AND o.created_at_ist >= '2026-09-28 00:00:00'
   AND o.created_at_ist < '2026-11-24 00:00:00'
GROUP BY a.experiment_group
ORDER BY a.experiment_group;

-- Important interpretation notes:
-- * The corrected order-level CSV allocates store costs to order rows that exist.
--   It does not independently represent fixed costs for store-nights with zero orders.
-- * For the experiment, the Python analysis explicitly included all 16 night-enabled
--   stores x 57 nights (including 16 zero-order store-nights) and allocated that
--   fixed cost by city. Therefore query 8 is an order-frequency/AOV comparison,
--   not a full reproduction of the experiment's customer-level margin test.
-- * Refund rows are adjustment records. Do not interpret their timestamps as
--   actual delivery operating hours. The Python experiment links refunds to
--   original eligible delivered orders.
-- * Cancelled rows have rider IDs, but a rider ID alone does not prove dispatch
--   or that the full rider cost was incurred.
