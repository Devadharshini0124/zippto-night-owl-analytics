
import duckdb
import pandas as pd
from pathlib import Path

con = duckdb.connect()

LAUNCH_DATE = "2026-09-28"
END_DATE = "2026-11-23"
NIGHTS = 57
NIGHT_STORE_COST_PER_CITY = 4 * 2300 * NIGHTS

# Source data
con.execute("""
CREATE VIEW orders AS
SELECT *
FROM read_csv_auto(
    'data/processed/order_level_margin_corrected.csv',
    header=true
)
""")

con.execute("""
CREATE VIEW assignments AS
SELECT *
FROM read_csv_auto(
    'data/raw/experiment_assignment.csv',
    header=true
)
""")

con.execute("""
CREATE VIEW stores AS
SELECT *
FROM read_csv_auto(
    'data/raw/stores.csv',
    header=true
)
""")

# Delivered orders since launch
con.execute(f"""
CREATE VIEW delivered AS
SELECT *
FROM orders
WHERE status = 'DELIVERED'
  AND order_date >= DATE '{LAUNCH_DATE}'
  AND order_date <= DATE '{END_DATE}'
""")

# Refund rows linked to the original delivered order.
# Use the original order's city, date and hour for attribution.
con.execute(f"""
CREATE VIEW refunds_linked AS
SELECT
    d.order_id AS original_order_id,
    d.customer_id,
    d.city,
    d.order_date,
    d.order_hour,
    d.order_hour BETWEEN 0 AND 3 AS is_night,
    ABS(r.gmv) AS refunded_gmv,
    0.22 * r.gmv AS refund_net_revenue
FROM orders r
JOIN orders d
  ON regexp_replace(r.order_id, '-R$', '') = d.order_id
WHERE r.status = 'REFUNDED'
  AND d.status = 'DELIVERED'
  AND d.order_date >= DATE '{LAUNCH_DATE}'
  AND d.order_date <= DATE '{END_DATE}'
""")

# Aggregate delivered and refund revenue by original night/day segment.
con.execute("""
CREATE VIEW segment_financials AS
WITH delivered_fin AS (
    SELECT
        CASE WHEN order_hour BETWEEN 0 AND 3
             THEN 'Night' ELSE 'Day' END AS segment,
        COUNT(*) AS delivered_orders,
        SUM(gmv) AS delivered_gmv,
        SUM(net_revenue) AS delivered_net_revenue,
        SUM(rider_cost) AS rider_cost,
        SUM(packaging_cost) AS packaging_cost
    FROM delivered
    GROUP BY 1
),
refund_fin AS (
    SELECT
        CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS segment,
        SUM(refund_net_revenue) AS refund_net_revenue,
        SUM(refunded_gmv) AS refunded_gmv
    FROM refunds_linked
    GROUP BY 1
)
SELECT
    d.segment,
    d.delivered_orders,
    d.delivered_gmv,
    d.delivered_net_revenue + COALESCE(r.refund_net_revenue, 0)
        AS net_revenue_after_refunds,
    d.rider_cost,
    d.packaging_cost,
    COALESCE(r.refunded_gmv, 0) AS refunded_gmv
FROM delivered_fin d
LEFT JOIN refund_fin r USING (segment)
""")

queries = []

def add_answer(question, answer, sql):
    queries.append({
        "question": question,
        "answer": str(answer),
        "query": sql.strip()
    })

# Q1: Delivered orders after cleaning, all available dates
q1 = """
SELECT COUNT(*) AS delivered_orders
FROM orders
WHERE status = 'DELIVERED'
"""
add_answer(
    "1. Delivered orders after cleaning (all 16 weeks)",
    con.execute(q1).fetchone()[0],
    q1
)

# Q2: Net GMV by city = delivered GMV less refunds linked to originals
q2 = f"""
WITH delivered_city AS (
    SELECT city, SUM(gmv) AS delivered_gmv
    FROM delivered
    GROUP BY city
),
refund_city AS (
    SELECT city, SUM(refunded_gmv) AS refunded_gmv
    FROM refunds_linked
    GROUP BY city
)
SELECT
    d.city,
    d.delivered_gmv - COALESCE(r.refunded_gmv, 0) AS net_gmv
FROM delivered_city d
LEFT JOIN refund_city r USING (city)
ORDER BY net_gmv DESC
"""
result = con.execute(q2).df()
add_answer("2. Net GMV by city since launch (ranked)",
           result.to_dict(orient="records"), q2)

# Q3: Night order share
q3 = """
SELECT
    100.0 * COUNT(*) FILTER (WHERE order_hour BETWEEN 0 AND 3)
    / COUNT(*) AS night_order_share_pct
FROM delivered
"""
add_answer("3. Share of delivered orders that are night orders (%)",
           con.execute(q3).fetchone()[0], q3)

# Q4: AOV by night/day, based on delivered GMV
q4 = """
SELECT
    CASE WHEN order_hour BETWEEN 0 AND 3
         THEN 'Night' ELSE 'Day' END AS segment,
    SUM(gmv) / COUNT(*) AS aov
FROM delivered
GROUP BY 1
ORDER BY 1
"""
result = con.execute(q4).df()
add_answer("4. AOV (GMV) of night and day orders",
           result.to_dict(orient="records"), q4)

# Q5: On-time percentage by night/day
q5 = """
SELECT
    CASE WHEN order_hour BETWEEN 0 AND 3
         THEN 'Night' ELSE 'Day' END AS segment,
    100.0 * COUNT(*) FILTER (
        WHERE delivered_minutes <= promised_minutes
    ) / COUNT(*) AS on_time_pct
FROM delivered
GROUP BY 1
ORDER BY 1
"""
result = con.execute(q5).df()
add_answer("5. On-time delivery percentage, night vs day",
           result.to_dict(orient="records"), q5)

# Q6: CM/order by segment.
# Store cost is charged to Night, including all 16 stores' zero-order nights.
q6 = f"""
SELECT
    segment,
    delivered_orders,
    net_revenue_after_refunds,
    rider_cost,
    packaging_cost,
    CASE WHEN segment = 'Night'
         THEN {16 * 2300 * NIGHTS} ELSE 0 END AS night_store_cost,
    (
        net_revenue_after_refunds
        - rider_cost
        - packaging_cost
        - CASE WHEN segment = 'Night'
               THEN {16 * 2300 * NIGHTS} ELSE 0 END
    ) / delivered_orders AS contribution_margin_per_order
FROM segment_financials
ORDER BY segment
"""
result = con.execute(q6).df()
add_answer("6. Contribution margin per delivered order, night vs day",
           result.to_dict(orient="records"), q6)

# Q7: City with most negative night CM/order.
# Each city has 4 night-enabled stores; all 57 nights are charged.
q7 = f"""
WITH city_delivered AS (
    SELECT
        city,
        COUNT(*) AS night_delivered_orders,
        SUM(net_revenue) AS delivered_net_revenue,
        SUM(rider_cost) AS rider_cost,
        SUM(packaging_cost) AS packaging_cost
    FROM delivered
    WHERE order_hour BETWEEN 0 AND 3
    GROUP BY city
),
city_refunds AS (
    SELECT
        city,
        SUM(refund_net_revenue) AS refund_net_revenue
    FROM refunds_linked
    WHERE is_night
    GROUP BY city
)
SELECT
    d.city,
    d.night_delivered_orders,
    (
        d.delivered_net_revenue
        + COALESCE(r.refund_net_revenue, 0)
        - d.rider_cost
        - d.packaging_cost
        - {NIGHT_STORE_COST_PER_CITY}
    ) / d.night_delivered_orders AS night_cm_per_order
FROM city_delivered d
LEFT JOIN city_refunds r USING (city)
ORDER BY night_cm_per_order ASC
"""
result = con.execute(q7).df()
add_answer("7. City with the most negative night CM per order",
           result.to_dict(orient="records"), q7)

# Q8: Night repeat rate among customers with >=1 night order
q8 = """
WITH customer_nights AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM delivered
    WHERE order_hour BETWEEN 0 AND 3
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS customers_with_night_order,
    COUNT(*) FILTER (WHERE night_orders >= 2) AS repeat_customers,
    100.0 * COUNT(*) FILTER (WHERE night_orders >= 2)
        / COUNT(*) AS night_repeat_rate_pct
FROM customer_nights
"""
add_answer("8. Night repeat rate",
           con.execute(q8).df().to_dict(orient="records"), q8)

# Q9: Refunded GMV / delivered original GMV, by original order segment
q9 = """
WITH delivered_gmv AS (
    SELECT
        CASE WHEN order_hour BETWEEN 0 AND 3
             THEN 'Night' ELSE 'Day' END AS segment,
        SUM(gmv) AS gmv
    FROM delivered
    GROUP BY 1
),
refund_gmv AS (
    SELECT
        CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS segment,
        SUM(refunded_gmv) AS refunded_gmv
    FROM refunds_linked
    GROUP BY 1
)
SELECT
    d.segment,
    COALESCE(r.refunded_gmv, 0) AS refunded_gmv,
    d.gmv,
    100.0 * COALESCE(r.refunded_gmv, 0) / d.gmv AS refund_rate_pct
FROM delivered_gmv d
LEFT JOIN refund_gmv r USING (segment)
ORDER BY d.segment
"""
result = con.execute(q9).df()
add_answer("9. Refund rate by original night/day order segment",
           result.to_dict(orient="records"), q9)

# Q10: Exact duplicate rows removed (from audit)
q10 = """
SELECT 1133 AS exact_duplicate_rows_removed
"""
add_answer("10. Exact duplicate order rows removed", 1133, q10)

# Q11: Raw UTC timestamp rows (raw text, before timestamp parsing)
q11 = """
SELECT COUNT(*) AS utc_timestamp_rows
FROM read_csv(
    'data/raw/orders.csv',
    header=true,
    all_varchar=true
)
WHERE regexp_matches(created_at, 'Z$')
"""
add_answer(
    "11. Raw rows with UTC timestamps",
    con.execute(q11).fetchone()[0],
    q11
)

# Q12: Night delivered orders per assigned user; denominator includes zero-order users
q12 = """
WITH night_orders_per_user AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM delivered
    WHERE order_hour BETWEEN 0 AND 3
    GROUP BY customer_id
),
group_rates AS (
    SELECT
        a.experiment_group,
        COUNT(*) AS assigned_users,
        SUM(COALESCE(n.night_orders, 0)) AS night_orders,
        SUM(COALESCE(n.night_orders, 0)) * 1.0 / COUNT(*)
            AS night_orders_per_assigned_user
    FROM assignments a
    LEFT JOIN night_orders_per_user n
      ON a.customer_id = n.customer_id
    GROUP BY a.experiment_group
)
SELECT
    experiment_group,
    assigned_users,
    night_orders,
    night_orders_per_assigned_user,
    100.0 * (
        (SELECT night_orders_per_assigned_user
         FROM group_rates
         WHERE experiment_group = 'free_delivery')
        /
        NULLIF(
            (SELECT night_orders_per_assigned_user
             FROM group_rates
             WHERE experiment_group = 'control'),
            0
        ) - 1
    ) AS lift_pct
FROM group_rates
ORDER BY experiment_group
"""
result = con.execute(q12).df()
add_answer("12. Night orders per assigned user by experiment group and % lift",
           result.to_dict(orient="records"), q12)

# Save and display answer/query table
answers = pd.DataFrame(queries)
Path("data/processed").mkdir(parents=True, exist_ok=True)
answers.to_csv("data/processed/m3_answers.csv", index=False)

print("\n========== M3 ANSWERS AND QUERIES ==========")
for i, row in answers.iterrows():
    print(f"\n{row['question']}")
    print("ANSWER:", row["answer"])
    print("QUERY:\n", row["query"])

print("\nSaved: data/processed/m3_answers.csv")
