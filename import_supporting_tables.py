
import pandas as pd
import mysql.connector
from getpass import getpass

FILES = [
    ("data/raw/experiment_assignment.csv", "experiment_assignment"),
    ("data/raw/customers.csv", "customers"),
    ("data/raw/stores.csv", "stores"),
    ("data/raw/cost_rider_by_hour.csv", "rider_cost_by_hour"),
]

print("Connecting to MySQL...")
password = getpass("Enter MySQL root password: ")

conn = mysql.connector.connect(
    host="localhost",
    user="root",
    password=password,
    database="zippto_night_owl"
)

cursor = conn.cursor()
print("MySQL connected successfully!")

for file_path, table in FILES:
    print(f"\nImporting {table}...")

    df = pd.read_csv(file_path)

    # Convert boolean values to MySQL-compatible integers
    if table == "stores":
        df["night_enabled"] = df["night_enabled"].map(
            lambda x: int(str(x).strip().lower() in ["true", "1", "yes"])
        )

    columns = list(df.columns)
    column_names = ", ".join(f"`{c}`" for c in columns)
    placeholders = ", ".join(["%s"] * len(columns))

    sql = f"""
        INSERT IGNORE INTO `{table}`
        ({column_names})
        VALUES ({placeholders})
    """

    df = df.astype(object).where(pd.notna(df), None)

    rows = [
        tuple(
            value.item() if hasattr(value, "item") else value
            for value in row
        )
        for row in df.itertuples(index=False, name=None)
    ]

    cursor.executemany(sql, rows)
    conn.commit()

    print(
        f"Completed: {table} | "
        f"Processed: {len(rows)} | "
        f"New rows inserted: {cursor.rowcount}"
    )

cursor.close()
conn.close()

print("\nALL SUPPORTING TABLE IMPORTS COMPLETED!")
