-- TOTAL CLEANED DELIVERED ORDERS
-- Q1
SELECT COUNT(*) AS delivered_orders
FROM orders;

-- NET GMV BY CITY, RANKED
-- Q2
SELECT
    city,
    ROUND(SUM(net_gmv), 2) AS net_gmv,
    RANK() OVER (
        ORDER BY SUM(net_gmv) DESC
    ) AS city_rank
FROM orders
WHERE since_launch = TRUE
GROUP BY city
ORDER BY city_rank;

-- PERCENTAGE OF NIGHT ORDERS
-- Q3
SELECT
    ROUND(
        100.0 * SUM(
            CASE
                WHEN hour_band = 'Night' THEN 1
                ELSE 0
            END
        ) / COUNT(*),
        4
    ) AS night_order_percentage
FROM orders
WHERE since_launch = TRUE;

-- AVERAGE ORDER VALUE
-- Q4
SELECT
    hour_band,
    ROUND(AVG(gmv), 2) AS average_order_value
FROM orders
WHERE since_launch = TRUE
GROUP BY hour_band;

-- ON-TIME DELIVERY PERCENTAGE
-- Q5
SELECT
    hour_band,
    ROUND(
        AVG(
            CASE
                WHEN on_time = TRUE THEN 1.0
                ELSE 0.0
            END
        ) * 100,
        4
    ) AS on_time_percentage
FROM orders
WHERE since_launch = TRUE
GROUP BY hour_band;

-- CONTRIBUTION MARGIN PER ORDER 
-- Q6
WITH margins AS (
    SELECT 
        hour_band,
        COUNT(*) AS total_orders,
        SUM(contribution_margin) AS total_margin
    FROM orders
    WHERE since_launch = TRUE
    GROUP BY hour_band
)
SELECT
    hour_band,
    ROUND(
        (total_margin -
            CASE
                WHEN hour_band = 'Night' THEN (
                    SELECT COALESCE(SUM(fixed_cost), 0)
                    FROM store_nights
                    WHERE night_order_count = 0
                )
                ELSE 0
            END
        ) / total_orders,
        2
    ) AS margin_per_order
FROM margins;

-- CITY WITH NEGATIVE MARGIN 
-- Q7
WITH city_margin AS (
    SELECT
        city,
        COUNT(*) AS total_orders,
        SUM(contribution_margin) AS total_margin
    FROM orders
    WHERE since_launch = TRUE
        AND hour_band = 'Night'
    GROUP BY city
),
empty_costs AS (
    SELECT
        city,
        SUM(fixed_cost) AS empty_cost
    FROM store_nights
    WHERE night_order_count = 0
    GROUP BY city
)
SELECT
    c.city,
    ROUND(
        (c.total_margin - COALESCE(e.empty_cost, 0))
        / c.total_orders,
        2
    ) AS margin_per_order
FROM city_margin c
LEFT JOIN empty_costs e ON c.city = e.city
ORDER BY margin_per_order ASC
LIMIT 1;

-- NIGHT REPEAT RATE
-- Q8
WITH customer_orders AS (
    SELECT 
        customer_id,
        COUNT(*) AS night_orders
    FROM orders
    WHERE since_launch = TRUE
        AND hour_band = 'Night'
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS night_customers,
    COUNT(*) FILTER (
        WHERE night_orders >= 2
    ) AS repeat_customers,
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE night_orders >= 2
        ) / COUNT(*),
        4
    ) AS repeat_rate
FROM customer_orders;

-- REFUNDS
-- Q9
SELECT
    hour_band,
    ROUND(
        100.0 * SUM(refund_amount) / SUM(gmv),
        4
    ) AS refund_rate
FROM orders
WHERE since_launch = TRUE
GROUP BY hour_band;

-- DUPLICATE ORDER REMOVING
-- Q10
SELECT
    COUNT(*) - COUNT(DISTINCT order_id)
    AS duplicate_rows_removed
FROM raw_orders;

-- RAW UTC TIMESTAMPS
-- Q11
SELECT
    COUNT(*) AS utc_rows
FROM raw_orders
WHERE source_system = 'legacy_pos';

-- FREE DELIVERY EXPERIMENT
-- Q12
WITH experiment_metrics AS (
    SELECT
        e.experiment_group,
        COUNT(DISTINCT e.customer_id) AS assigned_users,
        COUNT(o.order_id) AS night_orders,
        1.0 * COUNT(o.order_id) /
            COUNT(DISTINCT e.customer_id)
            AS orders_per_user
    FROM experiment_assignment e
    LEFT JOIN orders o
        ON e.customer_id = o.customer_id
        AND o.since_launch = TRUE
        AND o.hour_band = 'Night'
    GROUP BY e.experiment_group
)
SELECT
    experiment_group,
    assigned_users,
    night_orders,
    ROUND(orders_per_user, 6) AS orders_per_user,
    CASE
        WHEN experiment_group = 'free_delivery'
        THEN ROUND(
            100.0 * (
                orders_per_user / (
                    SELECT orders_per_user
                    FROM experiment_metrics
                    WHERE experiment_group = 'control'
                ) - 1
            ), 4
        )
    END AS lift_percentage
FROM experiment_metrics;

