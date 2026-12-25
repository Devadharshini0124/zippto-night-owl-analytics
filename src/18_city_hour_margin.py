
import pandas as pd

df = pd.read_csv(
    "data/processed/order_level_margin_corrected.csv"
)

df = df[df["status"].isin(["DELIVERED", "REFUNDED"])].copy()

# Night Owl hours only: midnight to 3:59 AM
night = df[df["order_hour"].between(0, 3)].copy()

summary = night.groupby(["city", "order_hour"]).agg(
    orders=("order_id", "count"),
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
    "outputs/city_hour_night_margin.csv",
    index=False
)

print("===== CITY × NIGHT HOUR MARGIN =====")
print(summary.round(2).to_string(index=False))

print("\n===== CITY-WISE NIGHT SUMMARY =====")

city_summary = night.groupby("city").agg(
    orders=("order_id", "count"),
    contribution_margin=("contribution_margin", "sum")
).reset_index()

city_summary["cm_per_order"] = (
    city_summary["contribution_margin"] / city_summary["orders"]
)

print(city_summary.round(2).to_string(index=False))

print("\nSaved: outputs/city_hour_night_margin.csv")
print("===== CHECK COMPLETED =====")
