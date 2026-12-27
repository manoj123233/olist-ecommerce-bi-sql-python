-- Run against the PostgreSQL tables created in 01_schema.sql.
-- Q1: Monthly GMV and orders. Aggregate items to order level before joining.
WITH delivered_orders AS (
  SELECT order_id, customer_id, DATE_TRUNC('month', order_purchase_timestamp)::date AS order_month
  FROM orders
  WHERE order_status = 'delivered'
    AND order_purchase_timestamp IS NOT NULL
),
order_gmv AS (
  SELECT order_id, SUM(price) AS gmv
  FROM order_items
  GROUP BY order_id
)
SELECT d.order_month, COUNT(DISTINCT d.order_id) AS orders,
       ROUND(SUM(g.gmv), 2) AS gmv,
       ROUND(SUM(g.gmv) / NULLIF(COUNT(DISTINCT d.order_id),0), 2) AS avg_order_gmv
FROM delivered_orders d JOIN order_gmv g USING (order_id)
GROUP BY d.order_month ORDER BY d.order_month;

-- Q2: Customer monthly activity and repeat-order sequence (window function).
WITH customer_orders AS (
  SELECT c.customer_unique_id, o.order_id, o.order_purchase_timestamp,
         ROW_NUMBER() OVER (
           PARTITION BY c.customer_unique_id ORDER BY o.order_purchase_timestamp
         ) AS purchase_number
  FROM orders o JOIN customers c USING (customer_id)
  WHERE o.order_status = 'delivered'
),
monthly AS (
  SELECT DATE_TRUNC('month', order_purchase_timestamp)::date AS order_month,
         COUNT(DISTINCT customer_unique_id) AS active_customers,
         COUNT(*) FILTER (WHERE purchase_number > 1) AS repeat_orders
  FROM customer_orders GROUP BY 1
)
SELECT * FROM monthly ORDER BY order_month;

-- Q3: Cohort retention. Cohort = first delivered purchase month.
WITH customer_months AS (
  SELECT DISTINCT c.customer_unique_id,
         DATE_TRUNC('month', o.order_purchase_timestamp)::date AS activity_month
  FROM orders o JOIN customers c USING (customer_id)
  WHERE o.order_status = 'delivered'
),
cohorts AS (
  SELECT customer_unique_id, MIN(activity_month) AS cohort_month
  FROM customer_months GROUP BY customer_unique_id
),
cohort_activity AS (
  SELECT cm.customer_unique_id, c.cohort_month, cm.activity_month,
         (EXTRACT(YEAR FROM AGE(cm.activity_month, c.cohort_month)) * 12
          + EXTRACT(MONTH FROM AGE(cm.activity_month, c.cohort_month)))::int AS month_number
  FROM customer_months cm JOIN cohorts c USING (customer_unique_id)
),
cohort_sizes AS (
  SELECT cohort_month, COUNT(*) AS cohort_size FROM cohorts GROUP BY cohort_month
)
SELECT a.cohort_month, a.month_number,
       COUNT(DISTINCT a.customer_unique_id) AS retained_customers,
       ROUND(100.0 * COUNT(DISTINCT a.customer_unique_id) / s.cohort_size, 2) AS retention_pct
FROM cohort_activity a JOIN cohort_sizes s USING (cohort_month)
GROUP BY a.cohort_month, a.month_number, s.cohort_size
ORDER BY a.cohort_month, a.month_number;

-- Q4: Churn proxy: no purchase in the final 90 days of the observed window.
WITH customer_last_purchase AS (
  SELECT c.customer_unique_id, MAX(o.order_purchase_timestamp) AS last_purchase
  FROM orders o JOIN customers c USING (customer_id)
  WHERE o.order_status = 'delivered'
  GROUP BY c.customer_unique_id
),
observation AS (SELECT MAX(order_purchase_timestamp) AS data_end FROM orders)
SELECT customer_unique_id, last_purchase,
       (SELECT data_end FROM observation) - last_purchase AS inactivity_duration
FROM customer_last_purchase, observation
WHERE last_purchase < observation.data_end - INTERVAL '90 days'
ORDER BY last_purchase;

-- Q5: High-value order diagnostics using the IQR rule.
WITH order_gmv AS (
  SELECT order_id, SUM(price) AS gmv FROM order_items GROUP BY order_id
),
quartiles AS (
  SELECT PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY gmv) AS q1,
         PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY gmv) AS q3
  FROM order_gmv
)
SELECT g.order_id, ROUND(g.gmv,2) AS order_gmv,
       ROUND(q.q3 + 1.5 * (q.q3-q.q1),2) AS upper_iqr_bound
FROM order_gmv g CROSS JOIN quartiles q
WHERE g.gmv > q.q3 + 1.5 * (q.q3-q.q1)
ORDER BY g.gmv DESC;
