import pandas as pd
import mysql.connector
from getpass import getpass

CSV_FILE = "data/processed/order_level_margin_mysql_final.csv"
BATCH_SIZE = 5000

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

total_inserted = 0
total_processed = 0

for chunk in pd.read_csv(CSV_FILE, chunksize=BATCH_SIZE):

    columns = list(chunk.columns)

    column_names = ", ".join(f"`{col}`" for col in columns)
    placeholders = ", ".join(["%s"] * len(columns))

    sql = f"""
        INSERT IGNORE INTO order_margin
        ({column_names})
        VALUES ({placeholders})
    """

    chunk = chunk.astype(object).where(pd.notna(chunk), None)

    rows = list(chunk.itertuples(index=False, name=None))

    cursor.executemany(sql, rows)
    conn.commit()

    total_processed += len(rows)
    total_inserted += cursor.rowcount

    print(
        f"Processed: {total_processed:,} / 335,647 | "
        f"New rows inserted: {total_inserted:,}"
    )

cursor.close()
conn.close()

print("\nIMPORT COMPLETED!")
print("New rows inserted:", total_inserted)
print("Total rows processed:", total_processed)