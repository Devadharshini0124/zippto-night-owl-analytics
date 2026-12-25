
import pandas as pd

df = pd.read_csv("data/raw/orders.csv")

# Select all records with repeated order IDs
dup = df[df.duplicated("order_id", keep=False)].copy()

print("TOTAL DUPLICATE RECORDS:", len(dup))

# Compare duplicate records
columns = [
    "customer_id",
    "store_id",
    "rider_id",
    "city",
    "created_at",
    "source_system",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "promised_minutes",
    "delivered_minutes",
    "is_test"
]

summary = dup.groupby("order_id")[columns].nunique(dropna=False)

print("\nDUPLICATE DIFFERENCE COUNTS")
print(summary.gt(1).sum().to_string())

print("\nSAMPLE DUPLICATE RECORDS")
print(
    dup.sort_values("order_id")
    .groupby("order_id")
    .head(2)
    .head(12)[["order_id"] + columns]
    .to_string(index=False)
)

print("\nTEST ORDER BREAKDOWN")
print(df.groupby(["is_test", "status"]).size().to_string())

print("\nSOURCE SYSTEM AND STATUS")
print(pd.crosstab(df["source_system"], df["status"]))

print("\nINVESTIGATION COMPLETE")
