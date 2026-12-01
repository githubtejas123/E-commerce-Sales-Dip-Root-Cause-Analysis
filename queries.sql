-- name: weekly_trend
-- Weekly orders, delivered revenue and average order value
SELECT strftime('%Y-%W', order_date) AS week,
       MIN(order_date) AS week_start,
       COUNT(*) AS orders_placed,
       SUM(CASE WHEN status = 'Delivered' THEN 1 ELSE 0 END) AS delivered_orders,
       SUM(CASE WHEN status = 'Delivered' THEN order_value ELSE 0 END) AS revenue,
       ROUND(AVG(CASE WHEN status = 'Delivered' THEN order_value END), 0) AS aov
FROM orders
GROUP BY week
ORDER BY week;

-- name: period_summary
-- Compare the two weeks before the dip with the two weeks of the dip
WITH tagged AS (
    SELECT *,
           CASE WHEN order_date BETWEEN '2026-02-23' AND '2026-03-08' THEN 'before'
                WHEN order_date BETWEEN '2026-03-09' AND '2026-03-22' THEN 'dip' END AS period
    FROM orders
)
SELECT period,
       COUNT(*) AS orders_placed,
       SUM(CASE WHEN status = 'Delivered' THEN 1 ELSE 0 END) AS delivered_orders,
       SUM(CASE WHEN status = 'Delivered' THEN order_value ELSE 0 END) AS revenue,
       ROUND(AVG(CASE WHEN status = 'Delivered' THEN order_value END), 0) AS aov,
       ROUND(100.0 * SUM(CASE WHEN status = 'Failed Payment' THEN 1 ELSE 0 END) / COUNT(*), 2) AS failed_pct,
       ROUND(100.0 * SUM(CASE WHEN status = 'Cancelled' THEN 1 ELSE 0 END) / COUNT(*), 2) AS cancelled_pct
FROM tagged
WHERE period IS NOT NULL
GROUP BY period
ORDER BY period DESC;

-- name: revenue_change_by_dimension
-- {dim} is replaced in Python (city, category, device, payment_method)
WITH tagged AS (
    SELECT {dim} AS segment,
           SUM(CASE WHEN order_date BETWEEN '2026-02-23' AND '2026-03-08' AND status = 'Delivered' THEN order_value ELSE 0 END) AS rev_before,
           SUM(CASE WHEN order_date BETWEEN '2026-03-09' AND '2026-03-22' AND status = 'Delivered' THEN order_value ELSE 0 END) AS rev_dip
    FROM orders
    GROUP BY {dim}
)
SELECT segment, rev_before, rev_dip,
       rev_dip - rev_before AS change,
       ROUND(100.0 * (rev_dip - rev_before) / rev_before, 1) AS change_pct
FROM tagged
ORDER BY change;

-- name: failure_rate_by_payment_device
-- Failed-payment rate for each payment method and device, before vs during the dip
SELECT payment_method, device,
       ROUND(100.0 * SUM(CASE WHEN order_date BETWEEN '2026-02-23' AND '2026-03-08' AND status = 'Failed Payment' THEN 1 ELSE 0 END)
             / NULLIF(SUM(CASE WHEN order_date BETWEEN '2026-02-23' AND '2026-03-08' THEN 1 ELSE 0 END), 0), 1) AS fail_pct_before,
       ROUND(100.0 * SUM(CASE WHEN order_date BETWEEN '2026-03-09' AND '2026-03-22' AND status = 'Failed Payment' THEN 1 ELSE 0 END)
             / NULLIF(SUM(CASE WHEN order_date BETWEEN '2026-03-09' AND '2026-03-22' THEN 1 ELSE 0 END), 0), 1) AS fail_pct_dip,
       SUM(CASE WHEN order_date BETWEEN '2026-03-09' AND '2026-03-22' AND status = 'Failed Payment' THEN 1 ELSE 0 END) AS failed_orders_dip
FROM orders
WHERE payment_method <> 'COD'
GROUP BY payment_method, device
ORDER BY fail_pct_dip DESC;

-- name: daily_upi_android_failure
-- Daily failed-payment rate for UPI on the Android app (to find the exact start and end dates)
SELECT order_date,
       COUNT(*) AS attempts,
       ROUND(100.0 * SUM(CASE WHEN status = 'Failed Payment' THEN 1 ELSE 0 END) / COUNT(*), 1) AS fail_pct
FROM orders
WHERE payment_method = 'UPI' AND device = 'Android App'
GROUP BY order_date
ORDER BY order_date;

-- name: pune_check
-- Side check: cancellation rate and delivery time in Pune vs other cities during the dip
SELECT CASE WHEN city = 'Pune' THEN 'Pune' ELSE 'Other cities' END AS city_group,
       ROUND(100.0 * SUM(CASE WHEN status = 'Cancelled' THEN 1 ELSE 0 END) / COUNT(*), 1) AS cancelled_pct,
       ROUND(AVG(delivery_days), 1) AS avg_delivery_days
FROM orders
WHERE order_date BETWEEN '2026-03-09' AND '2026-03-22'
GROUP BY city_group;
