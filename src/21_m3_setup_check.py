
import duckdb

con = duckdb.connect()

# Load project data as DuckDB views
con.execute("""
CREATE VIEW orders AS
SELECT *
FROM read_csv_auto(
    'data/processed/order_level_margin_corrected.csv',
    header = true
)
""")

con.execute("""
CREATE VIEW assignments AS
SELECT *
FROM read_csv_auto(
    'data/raw/experiment_assignment.csv',
    header = true
)
""")

con.execute("""
CREATE VIEW raw_orders AS
SELECT *
FROM read_csv_auto(
    'data/raw/orders.csv',
    header = true
)
""")

print("===== M3 DATA CONNECTION CHECK =====")

print("\n1. CLEANED ORDERS SCHEMA")
print(con.execute("DESCRIBE orders").df().to_string(index=False))

print("\n2. CLEANED ORDER DATE RANGE")
print(con.execute("""
SELECT
    MIN(CAST(order_date AS DATE)) AS first_order_date,
    MAX(CAST(order_date AS DATE)) AS last_order_date,
    COUNT(*) AS total_rows
FROM orders
""").df().to_string(index=False))

print("\n3. CLEANED ORDER STATUS")
print(con.execute("""
SELECT status, COUNT(*) AS rows
FROM orders
GROUP BY status
ORDER BY status
""").df().to_string(index=False))

print("\n4. EXPERIMENT ASSIGNMENT GROUPS")
print(con.execute("""
SELECT experiment_group, COUNT(*) AS assigned_users
FROM assignments
GROUP BY experiment_group
ORDER BY experiment_group
""").df().to_string(index=False))

print("\n5. RAW ORDER TIMESTAMP SOURCES")
print(con.execute("""
SELECT
    source_system,
    COUNT(*) AS raw_rows,
    COUNT(*) FILTER (
        WHERE regexp_matches(CAST(created_at AS VARCHAR), 'Z$')
    ) AS utc_timestamp_rows
FROM raw_orders
GROUP BY source_system
ORDER BY source_system
""").df().to_string(index=False))

print("\n===== CHECK COMPLETED =====")
