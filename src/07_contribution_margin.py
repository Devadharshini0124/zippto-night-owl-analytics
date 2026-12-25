
import pandas as pd
import json
import os

print("===== ZIPPTO CONTRIBUTION MARGIN ANALYSIS =====")

# --------------------------------------------------
# 1. LOAD DATA
# --------------------------------------------------

orders = pd.read_csv(
    "data/processed/clean_orders.csv",
    parse_dates=["created_at_ist"]
)

stores = pd.read_csv("data/raw/stores.csv")

rider_cost = pd.read_csv(
    "data/raw/cost_rider_by_hour.csv"
)

with open("data/raw/cost_sheet.json", "r") as f:
    cost_config = json.load(f)

print("Orders loaded:", len(orders))


# --------------------------------------------------
# 2. COST CONFIGURATION
# --------------------------------------------------

gross_margin_rate = cost_config["gross_margin_on_goods"]

packaging_cost = cost_config["packaging_cost_per_order"]

night_store_cost = cost_config[
    "night_store_cost_per_store_per_night_inr"
]


# --------------------------------------------------
# 3. MERGE STORE DETAILS
# --------------------------------------------------

stores["night_enabled"] = (
    stores["night_enabled"]
    .astype(str)
    .str.lower()
    .map({"true": True, "false": False})
)

orders = orders.merge(
    stores[["store_id", "night_enabled"]],
    on="store_id",
    how="left",
    validate="many_to_one"
)

print(
    "Orders without store match:",
    orders["night_enabled"].isna().sum()
)


# --------------------------------------------------
# 4. MERGE HOURLY RIDER COST
# --------------------------------------------------

orders = orders.merge(
    rider_cost,
    left_on="order_hour",
    right_on="hour",
    how="left",
    validate="many_to_one"
)

print(
    "Orders without rider cost:",
    orders["rider_cost_per_order"].isna().sum()
)


# --------------------------------------------------
# 5. CALCULATE NET REVENUE
# --------------------------------------------------

orders["net_revenue"] = (
    gross_margin_rate *
    (orders["gmv"] - orders["discount"])
    + orders["delivery_fee"]
)


# --------------------------------------------------
# 6. CALCULATE RIDER AND PACKAGING COST
# --------------------------------------------------

orders["rider_cost"] = orders["rider_cost_per_order"]

orders["packaging_cost"] = packaging_cost


# --------------------------------------------------
# 7. CALCULATE NIGHT STORE COST
# --------------------------------------------------
# Night period: 00:00 to 03:59 IST
# Allocate each store-night cost equally
# among orders from that store on that night.

orders["is_night_order"] = (
    orders["order_hour"].between(0, 3)
)

orders["store_night_key"] = (
    orders["store_id"].astype(str)
    + "_"
    + orders["order_date"].astype(str)
)

night_mask = (
    orders["is_night_order"]
    & orders["night_enabled"].eq(True)
)

night_orders = orders.loc[night_mask].copy()

night_order_counts = (
    night_orders.groupby("store_night_key")["order_id"]
    .transform("count")
)

orders["store_cost"] = 0.0

orders.loc[night_mask, "store_cost"] = (
    night_store_cost / night_order_counts
)


# --------------------------------------------------
# 8. CALCULATE CONTRIBUTION MARGIN
# --------------------------------------------------

orders["contribution_margin"] = (
    orders["net_revenue"]
    - orders["rider_cost"]
    - orders["packaging_cost"]
    - orders["store_cost"]
)

orders["contribution_margin_pct"] = (
    orders["contribution_margin"]
    / orders["net_revenue"].replace(0, pd.NA)
) * 100


# --------------------------------------------------
# 9. SAVE ORDER-LEVEL OUTPUT
# --------------------------------------------------

os.makedirs("outputs", exist_ok=True)

orders.to_csv(
    "data/processed/order_level_margin.csv",
    index=False
)


# --------------------------------------------------
# 10. CITY-WISE SUMMARY
# --------------------------------------------------

city_summary = (
    orders.groupby("city")
    .agg(
        orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost", "sum"),
        packaging_cost=("packaging_cost", "sum"),
        store_cost=("store_cost", "sum"),
        contribution_margin=("contribution_margin", "sum")
    )
    .reset_index()
)

city_summary["margin_per_order"] = (
    city_summary["contribution_margin"]
    / city_summary["orders"]
)

city_summary.to_csv(
    "outputs/city_margin_summary.csv",
    index=False
)


# --------------------------------------------------
# 11. HOUR-WISE SUMMARY
# --------------------------------------------------

hour_summary = (
    orders.groupby("order_hour")
    .agg(
        orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost", "sum"),
        packaging_cost=("packaging_cost", "sum"),
        store_cost=("store_cost", "sum"),
        contribution_margin=("contribution_margin", "sum")
    )
    .reset_index()
)

hour_summary["margin_per_order"] = (
    hour_summary["contribution_margin"]
    / hour_summary["orders"]
)

hour_summary.to_csv(
    "outputs/hour_margin_summary.csv",
    index=False
)


# --------------------------------------------------
# 12. CITY + HOUR SUMMARY
# --------------------------------------------------

city_hour_summary = (
    orders.groupby(["city", "order_hour"])
    .agg(
        orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost", "sum"),
        packaging_cost=("packaging_cost", "sum"),
        store_cost=("store_cost", "sum"),
        contribution_margin=("contribution_margin", "sum")
    )
    .reset_index()
)

city_hour_summary["margin_per_order"] = (
    city_hour_summary["contribution_margin"]
    / city_hour_summary["orders"]
)

city_hour_summary.to_csv(
    "outputs/city_hour_margin_summary.csv",
    index=False
)


# --------------------------------------------------
# 13. PRINT FINAL RESULTS
# --------------------------------------------------

print("\n===== CITY-WISE CONTRIBUTION MARGIN =====")

print(
    city_summary.round(2).to_string(index=False)
)

print("\n===== HOUR-WISE CONTRIBUTION MARGIN =====")

print(
    hour_summary.round(2).to_string(index=False)
)

print("\n===== OVERALL SUMMARY =====")

print("Total orders:", len(orders))

print(
    "Total GMV:",
    round(orders["gmv"].sum(), 2)
)

print(
    "Total net revenue:",
    round(orders["net_revenue"].sum(), 2)
)

print(
    "Total contribution margin:",
    round(orders["contribution_margin"].sum(), 2)
)

print(
    "Contribution margin per order:",
    round(orders["contribution_margin"].mean(), 2)
)

print("\n===== ANALYSIS COMPLETED =====")
