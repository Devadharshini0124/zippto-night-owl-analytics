
import pandas as pd

df = pd.read_csv(
    "data/processed/order_level_margin_corrected.csv"
)

df = df[df["status"].isin(["DELIVERED", "REFUNDED"])].copy()

df["period"] = df["order_hour"].apply(
    lambda h: "Night Owl (00-03)"
    if 0 <= h <= 3 else "Other hours"
)

summary = df.groupby("period").agg(
    orders=("order_id", "count"),
    gmv=("gmv", "sum"),
    net_revenue=("net_revenue", "sum"),
    rider_cost=("rider_cost", "sum"),
    packaging_cost=("packaging_cost", "sum"),
    store_cost=("store_cost", "sum"),
    contribution_margin=("contribution_margin", "sum")
).reset_index()

summary["cm_per_order"] = (
    summary["contribution_margin"] / summary["orders"]
)

summary["cm_percent_of_net_revenue"] = (
    summary["contribution_margin"]
    / summary["net_revenue"] * 100
)

print("===== NIGHT VS OTHER HOURS =====")
print(summary.round(2).to_string(index=False))

print("\n===== CHECK COMPLETED =====")
