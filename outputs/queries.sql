-- Q1
SELECT COUNT(*) AS delivered_orders FROM orders;

-- Q2
SELECT city, ROUND(SUM(net_gmv),2) AS net_gmv FROM orders WHERE launch=1 GROUP BY city ORDER BY net_gmv DESC;

-- Q3
SELECT 100.0*SUM(night)/COUNT(*) AS night_share_pct FROM orders WHERE launch=1;

-- Q4
SELECT night, AVG(gmv) AS aov FROM orders WHERE launch=1 GROUP BY night;

-- Q5
SELECT night, 100.0*AVG(ontime) AS ontime_pct FROM orders WHERE launch=1 GROUP BY night;

-- Q6
SELECT night, (SUM(margin)-CASE WHEN night=1 THEN COALESCE((SELECT SUM(cost) FROM store_nights WHERE n=0),0) ELSE 0 END)/COUNT(*) AS margin_per_order FROM orders WHERE launch=1 GROUP BY night;

-- Q7
SELECT city,(SUM(margin)-COALESCE((SELECT SUM(cost) FROM store_nights g WHERE g.n=0 AND g.city=o.city),0))/COUNT(*) AS margin_per_night_order FROM orders o WHERE launch=1 AND night=1 GROUP BY city ORDER BY margin_per_night_order LIMIT 1;

-- Q8
SELECT 100.0*SUM(CASE WHEN n>=2 THEN 1 ELSE 0 END)/COUNT(*) AS repeat_pct FROM (SELECT customer_id,COUNT(*) n FROM orders WHERE launch=1 AND night=1 GROUP BY customer_id);

-- Q9
SELECT night,100.0*SUM(refund)/SUM(gmv) AS refund_pct FROM orders WHERE launch=1 GROUP BY night;

-- Q10
SELECT COUNT(*)-COUNT(DISTINCT order_id) AS duplicate_rows_removed FROM raw_orders;

-- Q11
SELECT COUNT(*) AS raw_utc_rows FROM raw_orders WHERE created_at LIKE '%Z';

-- Q12
WITH rates AS (SELECT experiment_group, SUM(COALESCE(n,0))*1.0/COUNT(*) AS night_orders_per_user FROM (SELECT a.customer_id,a.experiment_group,COUNT(o.order_id) n FROM assignments a LEFT JOIN orders o ON a.customer_id=o.customer_id AND o.launch=1 AND o.night=1 GROUP BY a.customer_id,a.experiment_group) GROUP BY experiment_group) SELECT MAX(CASE WHEN experiment_group='free_delivery' THEN night_orders_per_user END) AS free_rate, MAX(CASE WHEN experiment_group='control' THEN night_orders_per_user END) AS control_rate, 100.0*(MAX(CASE WHEN experiment_group='free_delivery' THEN night_orders_per_user END)/MAX(CASE WHEN experiment_group='control' THEN night_orders_per_user END)-1) AS lift_pct FROM rates;