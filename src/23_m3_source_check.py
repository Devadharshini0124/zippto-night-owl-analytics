import duckdb

con = duckdb.connect()

for name, path in [
    ("stores", "data/raw/stores.csv"),
    ("cost_rider", "data/raw/cost_rider_by_hour.csv"),
]:
    print(f"\n===== {name.upper()} =====")
    print(con.execute(f"""
        SELECT *
        FROM read_csv_auto('{path}', header=true)
        LIMIT 10
    """).df().to_string(index=False))

print("\n===== NIGHT-ENABLED STORE COUNTS =====")
print(con.execute("""
    SELECT city, night_enabled, COUNT(*) AS stores
    FROM read_csv_auto('data/raw/stores.csv', header=true)
    GROUP BY city, night_enabled
    ORDER BY city, night_enabled
""").df().to_string(index=False))