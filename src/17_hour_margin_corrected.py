
import pandas as pd

df = pd.read_csv(
    "data/processed/order_level_margin_corrected.csv"
)

# Delivered + refund adjustments only
df = df[df["status"].isin(["DELIVERED", "REFUNDED"])].copy()

summary = df.groupby("order_hour").agg(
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

summary.to_csv(
    "outputs/hour_margin_corrected.csv",
    index=False
)

print("===== CORRECTED HOUR-WISE MARGIN =====")
print(summary.round(2).to_string(index=False))

print("\n===== NIGHT HOURS (00:00–03:59) =====")
night = summary[summary["order_hour"].between(0, 3)]
print(night.round(2).to_string(index=False))

print("\nSaved: outputs/hour_margin_corrected.csv")
print("===== CHECK COMPLETED =====")
