
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

orders = pd.read_csv(
    ROOT / "data/processed/clean_orders.csv"
)

assignments = pd.read_csv(
    ROOT / "data/raw/experiment_assignment.csv"
)

# Use the already normalized IST timestamp.
orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"],
    errors="coerce"
)

orders["order_date"] = pd.to_datetime(
    orders["order_date"],
    errors="coerce"
)

assignments["assigned_at"] = pd.to_datetime(
    assignments["assigned_at"],
    format="mixed",
    errors="coerce"
)

# Night orders: 00:00 to 03:59 IST
night = orders[
    (orders["status"] == "DELIVERED") &
    (orders["order_date"] >= "2026-09-28") &
    (orders["order_date"] <= "2026-11-23") &
    (orders["order_hour"].between(0, 3))
].copy()

# Match customer assignments
matched = night.merge(
    assignments,
    on="customer_id",
    how="inner",
    validate="many_to_one"
)

# Only orders on or after assignment
eligible = matched[
    matched["created_at_ist"] >= matched["assigned_at"]
].copy()

# Keep zero-order users in denominator
group_users = (
    assignments.groupby("experiment_group")["customer_id"]
    .nunique()
)

group_orders = (
    eligible.groupby("experiment_group")
    .size()
)

result = pd.DataFrame({
    "assigned_users": group_users,
    "night_orders": group_orders
}).fillna(0)

result["night_orders_per_user"] = (
    result["night_orders"] / result["assigned_users"]
)

control = result.loc[
    "control", "night_orders_per_user"
]

treatment = result.loc[
    "free_delivery", "night_orders_per_user"
]

lift = (treatment / control - 1) * 100

print("TOTAL NIGHT DELIVERED ORDERS:", len(night))
print("ELIGIBLE POST-ASSIGNMENT NIGHT ORDERS:", len(eligible))

print("\nEXPERIMENT RESULTS")
print(result.to_string())

print(f"\nNIGHT ORDER LIFT: {lift:.2f}%")

print("\nVALIDATION:")
print(
    "Eligible orders <= total night orders:",
    len(eligible) <= len(night)
)
