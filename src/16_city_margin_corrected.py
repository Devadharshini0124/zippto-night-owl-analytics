
import pandas as pd

df = pd.read_csv(
    "data/processed/order_level_margin_corrected.csv"
)

# Provisional reporting: delivered + refund adjustments
df = df[df["status"].isin(["DELIVERED", "REFUNDED"])].copy()

summary = df.groupby("city").agg(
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

summary = summary.sort_values(
    "contribution_margin", ascending=False
)

summary.to_csv(
    "outputs/city_margin_corrected.csv",
    index=False
)

print("===== CORRECTED CITY MARGIN =====")
print(summary.round(2).to_string(index=False))

print("\nSaved: outputs/city_margin_corrected.csv")
print("===== CHECK COMPLETED =====")
