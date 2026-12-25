
import pandas as pd

df = pd.read_csv("data/processed/order_level_margin.csv")

print("===== CORRECTED CONTRIBUTION MARGIN =====")

# Refund rows are revenue adjustments against original delivered orders.
refund_mask = df["status"] == "REFUNDED"

# Avoid charging operational costs twice.
df.loc[refund_mask, "rider_cost"] = 0
df.loc[refund_mask, "packaging_cost"] = 0
df.loc[refund_mask, "store_cost"] = 0

df["contribution_margin"] = (
    df["net_revenue"]
    - df["rider_cost"]
    - df["packaging_cost"]
    - df["store_cost"]
)

# Save corrected order-level data
df.to_csv(
    "data/processed/order_level_margin_corrected.csv",
    index=False
)

print("\n1. STATUS-WISE SUMMARY")

status_summary = df.groupby("status").agg(
    orders=("order_id", "count"),
    gmv=("gmv", "sum"),
    net_revenue=("net_revenue", "sum"),
    rider_cost=("rider_cost", "sum"),
    packaging_cost=("packaging_cost", "sum"),
    store_cost=("store_cost", "sum"),
    contribution_margin=("contribution_margin", "sum")
)

print(status_summary.round(2).to_string())

print("\n2. OVERALL SUMMARY")

print("Orders:", len(df))
print("GMV:", round(df["gmv"].sum(), 2))
print("Net revenue:", round(df["net_revenue"].sum(), 2))
print("Contribution margin:",
      round(df["contribution_margin"].sum(), 2))
print("Contribution margin per order:",
      round(df["contribution_margin"].mean(), 2))

print("\nCorrected file saved:")
print("data/processed/order_level_margin_corrected.csv")

print("\n===== CHECK COMPLETED =====")
