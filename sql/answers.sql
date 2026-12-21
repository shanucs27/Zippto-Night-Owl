-- Q01 Clean delivered orders
SELECT COUNT(*) AS delivered_orders FROM orders;
-- Q02 Net GMV by city
SELECT city, ROUND(SUM(gmv-refund),2) AS net_gmv,
       RANK() OVER (ORDER BY SUM(gmv-refund) DESC) AS rank
FROM launch_orders GROUP BY city ORDER BY rank;
-- Q03 Night order share
SELECT ROUND(100.0*SUM(band='Night')/COUNT(*),4) AS night_share_pct
FROM launch_orders;
-- Q04 GMV AOV
SELECT band, ROUND(AVG(gmv),4) AS aov
FROM launch_orders GROUP BY band;
-- Q05 On-time rate
SELECT band, ROUND(100.0*AVG(on_time),4) AS on_time_pct
FROM launch_orders GROUP BY band;
-- Q06 Full contribution per order, including idle store-nights
WITH f AS (
  SELECT band, COUNT(*) AS n, SUM(variable_cm) AS variable_cm
  FROM launch_orders GROUP BY band
), c AS (SELECT SUM(cost) AS fixed_cost FROM store_nights)
SELECT band, n, ROUND((variable_cm-
  CASE WHEN band='Night' THEN fixed_cost ELSE 0 END)/n,4) AS cm_per_order
FROM f CROSS JOIN c;
-- Q07 Most negative city
WITH f AS (
 SELECT city,COUNT(*) AS n,SUM(variable_cm) AS variable_cm
 FROM launch_orders WHERE band='Night' GROUP BY city
), c AS (SELECT city,SUM(cost) AS fixed_cost FROM store_nights GROUP BY city)
SELECT f.city,ROUND((variable_cm-fixed_cost)/n,4) AS cm_per_order
FROM f JOIN c USING(city) ORDER BY cm_per_order LIMIT 1;
-- Q08 Night repeat
WITH n AS (
 SELECT customer_id,COUNT(*) AS orders FROM launch_orders
 WHERE band='Night' GROUP BY customer_id
)
SELECT COUNT(*) AS night_customers,SUM(orders>=2) AS repeaters,
 ROUND(100.0*AVG(orders>=2),4) AS repeat_pct FROM n;
-- Q09 Refunded GMV share
SELECT band,ROUND(100.0*SUM(refund)/SUM(gmv),4) AS refund_pct
FROM launch_orders GROUP BY band;
-- Q10 Duplicate rows removed
SELECT value AS duplicate_rows FROM audit WHERE metric='duplicate_rows';
-- Q11 Raw UTC rows before deduplication
SELECT value AS raw_utc_rows FROM audit WHERE metric='raw_utc_rows';
-- Q12 ITT frequency, including users with zero orders
WITH n AS (
 SELECT customer_id,COUNT(*) AS night_orders FROM launch_orders
 WHERE band='Night' GROUP BY customer_id
), g AS (
 SELECT experiment_group,COUNT(*) AS users,
 SUM(COALESCE(night_orders,0)) AS night_orders,
 AVG(COALESCE(night_orders,0.0)) AS per_user
 FROM assignments LEFT JOIN n USING(customer_id) GROUP BY experiment_group
)
SELECT experiment_group, users, night_orders, ROUND(per_user,6) AS per_user,
 ROUND(100.0*(per_user/(SELECT per_user FROM g
 WHERE experiment_group='control')-1),4) AS lift_vs_control_pct FROM g;
