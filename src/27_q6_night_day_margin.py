
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

LAUNCH_DATE = pd.Timestamp("2026-09-28")
END_DATE = pd.Timestamp("2026-11-23")

GROSS_MARGIN = 0.22
PACKAGING_COST = 7.0
STORE_COST_PER_NIGHT = 2300.0

# Load data
orders = pd.read_csv(
    ROOT / "data/processed/order_level_margin_corrected.csv"
)
stores = pd.read_csv(ROOT / "data/raw/stores.csv")
rider_costs = pd.read_csv(ROOT / "data/raw/cost_rider_by_hour.csv")

orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"], errors="coerce"
)

orders["order_hour"] = orders["created_at_ist"].dt.hour
orders["order_date"] = orders["created_at_ist"].dt.normalize()

# Delivered orders since launch
delivered = orders[
    (orders["created_at_ist"] >= LAUNCH_DATE)
    & (orders["created_at_ist"] <= END_DATE + pd.Timedelta(days=1))
    & (orders["status"] == "DELIVERED")
].copy()

delivered["period"] = delivered["order_hour"].between(0, 3).map(
    {True: "Night", False: "Day"}
)

# Financial inputs
rider_map = rider_costs.set_index("hour")["rider_cost_per_order"]

delivered["rider_cost_calc"] = delivered["order_hour"].map(rider_map)

if delivered["rider_cost_calc"].isna().any():
    raise ValueError("Missing rider cost mapping for some delivered orders.")

delivered["variable_margin"] = (
    GROSS_MARGIN * (delivered["gmv"] - delivered["discount"])
    + delivered["delivery_fee"]
    - delivered["rider_cost_calc"]
    - PACKAGING_COST
)

# Link refund rows to original delivered orders
refunds = orders[orders["status"] == "REFUNDED"].copy()

refunds["original_order_id"] = (
    refunds["order_id"].astype(str).str.replace(r"-R$", "", regex=True)
)

refund_links = refunds.merge(
    delivered[["order_id", "period"]],
    left_on="original_order_id",
    right_on="order_id",
    how="inner"
)

refund_links["refund_adjustment"] = GROSS_MARGIN * refund_links["gmv"]

refund_by_period = (
    refund_links.groupby("period")["refund_adjustment"].sum()
)

# Night fixed store cost, including zero-order store-nights
night_enabled = stores[
    stores["night_enabled"].astype(str).str.lower().isin(["true", "1"])
]

store_count = night_enabled["store_id"].nunique()
operating_nights = (END_DATE - LAUNCH_DATE).days + 1
total_night_store_cost = (
    store_count * operating_nights * STORE_COST_PER_NIGHT
)

# Calculate period summary
summary = delivered.groupby("period").agg(
    delivered_orders=("order_id", "count"),
    gmv=("gmv", "sum"),
    variable_margin=("variable_margin", "sum")
).reset_index()

summary["refund_adjustment"] = (
    summary["period"].map(refund_by_period).fillna(0)
)

summary["fixed_night_store_cost"] = summary["period"].map(
    {"Night": total_night_store_cost, "Day": 0.0}
)

summary["contribution_margin"] = (
    summary["variable_margin"]
    + summary["refund_adjustment"]
    - summary["fixed_night_store_cost"]
)

summary["contribution_margin_per_order"] = (
    summary["contribution_margin"] / summary["delivered_orders"]
)

summary["refund_rows_linked"] = summary["period"].map(
    refund_links.groupby("period").size()
).fillna(0).astype(int)

print("\n===== Q6: NIGHT VS DAY CONTRIBUTION MARGIN =====")
print(summary.round(2).to_string(index=False))

print("\nNight-enabled stores:", store_count)
print("Operating nights:", operating_nights)
print("Total fixed night store cost: ₹", round(total_night_store_cost, 2))
print("Linked refund rows:", len(refund_links))

summary.to_csv(
    ROOT / "outputs/q6_night_day_contribution_margin.csv",
    index=False
)

print("\nSaved: outputs/q6_night_day_contribution_margin.csv")
