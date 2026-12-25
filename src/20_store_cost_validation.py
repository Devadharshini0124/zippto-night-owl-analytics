
import pandas as pd

df = pd.read_csv(
    "data/processed/order_level_margin_corrected.csv"
)

df = df[df["status"].isin(["DELIVERED", "REFUNDED"])].copy()

night = df[df["order_hour"].between(0, 3)].copy()

# Store cost should only be allocated to night-enabled stores.
# Check allocated cost by city and store.
store_check = night.groupby(
    ["city", "store_id"]
).agg(
    orders=("order_id", "count"),
    allocated_store_cost=("store_cost", "sum")
).reset_index()

print("===== STORE COST VALIDATION =====")

print("\n1. Total allocated store cost:")
print(round(night["store_cost"].sum(), 2))

print("\n2. City-wise allocated store cost:")
print(
    night.groupby("city")["store_cost"]
    .sum().round(2).to_string()
)

print("\n3. Store-level sample:")
print(store_check.head(20).round(2).to_string(index=False))

print("\n4. Stores with zero allocated cost:")
print((store_check["allocated_store_cost"] == 0).sum())

print("\n===== CHECK COMPLETED =====")
