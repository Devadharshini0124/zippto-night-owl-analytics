
import pandas as pd

df = pd.read_csv("data/processed/order_level_margin.csv")

cancelled = df[df["status"] == "CANCELLED"].copy()

print("===== CANCELLED DELIVERY CHECK =====")

print("\n1. DELIVERED MINUTES SUMMARY")

print(cancelled["delivered_minutes"].describe())

print("\n2. NON-MISSING DELIVERED MINUTES")

print(
    "Count:",
    cancelled["delivered_minutes"].notna().sum()
)

print("\n3. MISSING DELIVERED MINUTES")

print(
    "Count:",
    cancelled["delivered_minutes"].isna().sum()
)

print("\n4. CANCELLED ORDERS BY DELIVERY TIME AVAILABILITY")

cancelled["delivery_time_available"] = (
    cancelled["delivered_minutes"].notna()
)

print(
    cancelled.groupby("delivery_time_available")
    .agg(
        orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        delivery_fee=("delivery_fee", "sum"),
        rider_cost=("rider_cost", "sum")
    )
    .round(2)
    .to_string()
)

print("\n===== CHECK COMPLETED =====")
