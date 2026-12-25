
import pandas as pd

orders = pd.read_csv("data/raw/orders.csv")

print("\n===== 1. DUPLICATE ORDER ID ANALYSIS =====")

dup = orders[orders.duplicated("order_id", keep=False)]

print("Rows involved:", len(dup))
print("Unique duplicate IDs:", dup["order_id"].nunique())

print("\nDuplicate IDs with different statuses:")
print(
    dup.groupby("order_id")["status"]
    .nunique()
    .value_counts()
)

print("\nDuplicate IDs with conflicting records:")
conflict = dup.groupby("order_id").agg(
    customer_count=("customer_id", "nunique"),
    status_count=("status", "nunique"),
    gmv_count=("gmv", "nunique"),
    timestamp_count=("created_at", "nunique")
)

print(conflict[
    (conflict["customer_count"] > 1) |
    (conflict["status_count"] > 1) |
    (conflict["gmv_count"] > 1) |
    (conflict["timestamp_count"] > 1)
].head(15))

print("\n===== 2. TIMEZONE ANALYSIS =====")

orders["has_utc_z"] = orders["created_at"].str.endswith("Z")

print("\nTimestamp format by source system:")
print(
    pd.crosstab(
        orders["source_system"],
        orders["has_utc_z"],
        margins=True
    )
)

print("\n===== 3. CITY STANDARDISATION CANDIDATES =====")

print(orders["city"].value_counts().to_string())

print("\n===== 4. REFUND SUMMARY =====")

print(
    orders[orders["status"] == "REFUNDED"]
    .groupby("city")
    .agg(
        refund_rows=("order_id", "size"),
        total_negative_gmv=("gmv", "sum")
    )
)

print("\nINVESTIGATION COMPLETED")
