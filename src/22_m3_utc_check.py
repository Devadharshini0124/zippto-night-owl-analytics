import duckdb

con = duckdb.connect()

print(con.execute("""
SELECT
    source_system,
    COUNT(*) AS raw_rows,
    COUNT(*) FILTER (
        WHERE regexp_matches(created_at, 'Z$')
    ) AS utc_timestamp_rows
FROM read_csv(
    'data/raw/orders.csv',
    header = true,
    all_varchar = true
)
GROUP BY source_system
ORDER BY source_system
""").df().to_string(index=False))