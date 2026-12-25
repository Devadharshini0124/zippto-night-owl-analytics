
import pandas as pd
import numpy as np
from pathlib import Path
from scipy.stats import (
    binomtest,
    chi2_contingency,
    t as student_t,
    norm
)

# =====================================================
# ZIPPTO NIGHT OWL - M4 EXPERIMENT ANALYSIS
# Intention-to-treat: customer is the randomized unit
# =====================================================

ROOT = Path(__file__).resolve().parents[1]

LAUNCH_DATE = pd.Timestamp("2026-09-28")
END_DATE = pd.Timestamp("2026-11-23")

PACKAGING_COST = 7.0
GROSS_MARGIN = 0.22
STORE_COST_PER_NIGHT = 2300.0

# -----------------------------------------------------
# 1. LOAD DATA
# -----------------------------------------------------

orders = pd.read_csv(
    ROOT / "data/processed/order_level_margin_corrected.csv"
)

assignments = pd.read_csv(
    ROOT / "data/raw/experiment_assignment.csv"
)

customers = pd.read_csv(
    ROOT / "data/raw/customers.csv"
)

stores = pd.read_csv(
    ROOT / "data/raw/stores.csv"
)

rider_costs = pd.read_csv(
    ROOT / "data/raw/cost_rider_by_hour.csv"
)

# -----------------------------------------------------
# 2. NORMALIZE DATES
# -----------------------------------------------------

orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"],
    format="mixed",
    errors="coerce"
)

orders["order_date"] = orders["created_at_ist"].dt.normalize()
orders["order_hour"] = orders["created_at_ist"].dt.hour

assignments["assigned_at"] = pd.to_datetime(
    assignments["assigned_at"],
    format="mixed",
    errors="coerce"
)

customers["signup_date"] = pd.to_datetime(
    customers["signup_date"],
    errors="coerce"
)

if orders["created_at_ist"].isna().any():
    raise ValueError("Missing order timestamps detected.")

if assignments["assigned_at"].isna().any():
    raise ValueError("Missing assignment timestamps detected.")

if assignments["customer_id"].duplicated().any():
    raise ValueError("Duplicate customer assignments detected.")

assignments["customer_id"] = assignments["customer_id"].astype(str)
orders["customer_id"] = orders["customer_id"].astype(str)
customers["customer_id"] = customers["customer_id"].astype(str)

# -----------------------------------------------------
# 3. CHECK RANDOMIZATION
# -----------------------------------------------------

users = assignments.merge(
    customers[["customer_id", "city", "signup_date"]],
    on="customer_id",
    how="left",
    validate="one_to_one"
)

control_users = users[
    users["experiment_group"] == "control"
]

treatment_users = users[
    users["experiment_group"] == "free_delivery"
]

n_control = len(control_users)
n_treatment = len(treatment_users)

if n_control == 0 or n_treatment == 0:
    raise ValueError("Both experiment groups must have users.")

split_p = binomtest(
    n_treatment,
    n_control + n_treatment,
    p=0.5
).pvalue

print("\n===== 1. RANDOMIZATION CHECK =====")

print("Total assigned users:", len(users))
print("Control:", n_control)
print("Free delivery:", n_treatment)
print("50/50 allocation test p-value:", round(split_p, 5))

# City balance
city_table = pd.crosstab(
    users["city"],
    users["experiment_group"]
)

city_chi2, city_p, _, _ = chi2_contingency(city_table)

print("\nCity balance:")
print(city_table)

print("City balance chi-square p-value:", round(city_p, 5))

# -----------------------------------------------------
# 4. BUILD POST-ASSIGNMENT NIGHT ORDER DATA
# -----------------------------------------------------

assigned_orders = orders.merge(
    assignments[["customer_id", "experiment_group", "assigned_at"]],
    on="customer_id",
    how="inner",
    validate="many_to_one"
)

eligible_originals = assigned_orders[
    (assigned_orders["created_at_ist"] >= assigned_orders["assigned_at"])
    & (assigned_orders["order_date"] >= LAUNCH_DATE)
    & (assigned_orders["order_date"] <= END_DATE)
    & (assigned_orders["order_hour"].between(0, 3))
    & (assigned_orders["status"].isin(["DELIVERED", "CANCELLED"]))
].copy()

night_delivered = eligible_originals[
    eligible_originals["status"] == "DELIVERED"
].copy()

print("\n===== 2. EXPERIMENT POPULATION =====")

print("Assigned users:", len(users))
print("Eligible night orders placed:", len(eligible_originals))
print("Eligible delivered night orders:", len(night_delivered))

# -----------------------------------------------------
# 5. CREATE USER-LEVEL OUTCOMES
# -----------------------------------------------------

user_metrics = users[
    ["customer_id", "experiment_group", "city", "signup_date"]
].copy()

placed_counts = (
    eligible_originals.groupby("customer_id")
    .size()
)

delivered_counts = (
    night_delivered.groupby("customer_id")
    .size()
)

user_metrics["night_orders_placed"] = (
    user_metrics["customer_id"]
    .map(placed_counts)
    .fillna(0)
)

user_metrics["night_orders_delivered"] = (
    user_metrics["customer_id"]
    .map(delivered_counts)
    .fillna(0)
)

# Conversion: at least one valid night order placed
user_metrics["placed_conversion"] = (
    user_metrics["night_orders_placed"] > 0
)

# Fulfilled conversion: at least one delivered night order
user_metrics["delivered_conversion"] = (
    user_metrics["night_orders_delivered"] > 0
)

# -----------------------------------------------------
# 6. CALCULATE AOV
# -----------------------------------------------------

night_delivered["gmv"] = pd.to_numeric(
    night_delivered["gmv"],
    errors="coerce"
)

customer_aov = (
    night_delivered.groupby("customer_id")
    .agg(
        customer_avg_aov=("gmv", "mean"),
        customer_gmv=("gmv", "sum"),
        customer_delivered_orders=("order_id", "count")
    )
    .reset_index()
)

user_metrics = user_metrics.merge(
    customer_aov[["customer_id", "customer_avg_aov"]],
    on="customer_id",
    how="left",
    validate="one_to_one"
)

# -----------------------------------------------------
# 7. VERIFY FREE DELIVERY IMPLEMENTATION
# -----------------------------------------------------

night_delivered["delivery_fee"] = pd.to_numeric(
    night_delivered["delivery_fee"],
    errors="coerce"
)

delivery_fee_summary = (
    night_delivered.groupby("experiment_group")
    .agg(
        orders=("order_id", "count"),
        avg_delivery_fee=("delivery_fee", "mean"),
        free_delivery_share=(
            "delivery_fee",
            lambda x: (x == 0).mean() * 100
        )
    )
    .reset_index()
)

print("\n===== 3. DELIVERY FEE VALIDATION =====")
print(delivery_fee_summary.round(2).to_string(index=False))

# -----------------------------------------------------
# 8. CALCULATE CONTRIBUTION MARGIN
# -----------------------------------------------------

# Use actual financial inputs from the cost sheet.
night_delivered["net_revenue_calc"] = (
    GROSS_MARGIN
    * (night_delivered["gmv"] - night_delivered["discount"])
    + night_delivered["delivery_fee"]
)

rider_map = rider_costs.set_index(
    "hour"
)["rider_cost_per_order"]

night_delivered["rider_cost_calc"] = (
    night_delivered["order_hour"].map(rider_map)
)

night_delivered["variable_margin"] = (
    night_delivered["net_revenue_calc"]
    - night_delivered["rider_cost_calc"]
    - PACKAGING_COST
)

# Fixed store cost for every night-enabled store
night_enabled_counts = (
    stores[stores["night_enabled"].astype(str).str.lower() == "true"]
    .groupby("city")["store_id"]
    .nunique()
)

operating_nights = (
    END_DATE - LAUNCH_DATE
).days + 1

city_fixed_cost = (
    night_enabled_counts
    * STORE_COST_PER_NIGHT
    * operating_nights
)

# Allocate each city's full fixed cost across its delivered
# experiment night orders, including cost from zero-order store-nights.
city_order_counts = (
    night_delivered.groupby("city")["order_id"]
    .count()
)

night_delivered["store_cost_allocated"] = (
    night_delivered["city"].map(city_fixed_cost)
    / night_delivered["city"].map(city_order_counts)
)

night_delivered["fully_loaded_margin"] = (
    night_delivered["variable_margin"]
    - night_delivered["store_cost_allocated"]
)

# Refund adjustments linked to eligible delivered night orders.
all_refunds = assigned_orders[
    assigned_orders["status"] == "REFUNDED"
].copy()

all_refunds["original_order_id"] = (
    all_refunds["order_id"]
    .astype(str)
    .str.replace(r"-R$", "", regex=True)
)

refund_links = all_refunds.merge(
    night_delivered[["order_id", "customer_id"]],
    left_on="original_order_id",
    right_on="order_id",
    how="inner",
    suffixes=("_refund", "_original"),
    validate="many_to_one"
)

refund_links["refund_net_revenue"] = (
    GROSS_MARGIN * refund_links["gmv"]
)

refund_adjustments = (
    refund_links.groupby("customer_id_original")["refund_net_revenue"]
    .sum()
)

margin_by_customer = (
    night_delivered.groupby("customer_id")["fully_loaded_margin"]
    .sum()
)

user_metrics["contribution_margin"] = (
    user_metrics["customer_id"]
    .map(margin_by_customer)
    .fillna(0)
    +
    user_metrics["customer_id"]
    .map(refund_adjustments)
    .fillna(0)
)

# -----------------------------------------------------
# 9. GROUP SUMMARY
# -----------------------------------------------------

group_rows = []

for group in ["control", "free_delivery"]:

    u = user_metrics[
        user_metrics["experiment_group"] == group
    ]

    od = night_delivered[
        night_delivered["experiment_group"] == group
    ]

    total_orders = len(od)
    total_gmv = od["gmv"].sum()

    total_margin = u["contribution_margin"].sum()

    group_rows.append({
        "experiment_group": group,
        "assigned_users": len(u),
        "placed_conversion_pct": 100 * u["placed_conversion"].mean(),
        "delivered_conversion_pct": 100 * u["delivered_conversion"].mean(),
        "night_orders_placed": int(u["night_orders_placed"].sum()),
        "night_orders_delivered": total_orders,
        "delivered_orders_per_user": u["night_orders_delivered"].mean(),
        "aov": total_gmv / total_orders if total_orders else np.nan,
        "margin_per_assigned_user": total_margin / len(u),
        "total_contribution_margin": total_margin
    })

group_summary = pd.DataFrame(group_rows)

print("\n===== 4. EXPERIMENT GROUP SUMMARY =====")
print(group_summary.round(4).to_string(index=False))

# -----------------------------------------------------
# 10. STATISTICAL TEST FUNCTIONS
# -----------------------------------------------------

def welch_test(treatment, control):

    x = np.asarray(pd.Series(treatment).dropna(), dtype=float)
    y = np.asarray(pd.Series(control).dropna(), dtype=float)

    n1, n0 = len(x), len(y)

    mean_difference = x.mean() - y.mean()

    v1 = x.var(ddof=1)
    v0 = y.var(ddof=1)

    a = v1 / n1
    b = v0 / n0

    se = np.sqrt(a + b)

    if se == 0:
        return {
            "difference": mean_difference,
            "ci_lower": mean_difference,
            "ci_upper": mean_difference,
            "p_value": 1.0
        }

    df = (a + b) ** 2 / (
        (a ** 2 / (n1 - 1))
        + (b ** 2 / (n0 - 1))
    )

    statistic = mean_difference / se

    p_value = 2 * student_t.sf(
        abs(statistic),
        df
    )

    critical = student_t.ppf(0.975, df)

    return {
        "difference": mean_difference,
        "ci_lower": mean_difference - critical * se,
        "ci_upper": mean_difference + critical * se,
        "p_value": p_value
    }


def proportion_test(treatment_success, treatment_n,
                    control_success, control_n):

    p1 = treatment_success / treatment_n
    p0 = control_success / control_n

    difference = p1 - p0

    pooled = (
        treatment_success + control_success
    ) / (treatment_n + control_n)

    se_test = np.sqrt(
        pooled * (1 - pooled)
        * (1 / treatment_n + 1 / control_n)
    )

    z_score = difference / se_test

    p_value = 2 * norm.sf(abs(z_score))

    se_ci = np.sqrt(
        p1 * (1 - p1) / treatment_n
        + p0 * (1 - p0) / control_n
    )

    return {
        "difference": difference,
        "ci_lower": difference - 1.96 * se_ci,
        "ci_upper": difference + 1.96 * se_ci,
        "p_value": p_value
    }


control = user_metrics[
    user_metrics["experiment_group"] == "control"
]

treatment = user_metrics[
    user_metrics["experiment_group"] == "free_delivery"
]


# -----------------------------------------------------
# 11. PLACED AND DELIVERED CONVERSION TESTS
# -----------------------------------------------------

placed_conversion_result = proportion_test(
    treatment["placed_conversion"].sum(),
    len(treatment),
    control["placed_conversion"].sum(),
    len(control)
)

delivered_conversion_result = proportion_test(
    treatment["delivered_conversion"].sum(),
    len(treatment),
    control["delivered_conversion"].sum(),
    len(control)
)

# -----------------------------------------------------
# 12. FREQUENCY TEST
# -----------------------------------------------------

frequency_result = welch_test(
    treatment["night_orders_delivered"],
    control["night_orders_delivered"]
)

# -----------------------------------------------------
# 13. AOV TEST
# Conditional on customers with at least one delivered order.
# This is descriptive, not a pure causal ITT estimate.
# -----------------------------------------------------

aov_treatment = treatment["customer_avg_aov"].dropna()
aov_control = control["customer_avg_aov"].dropna()

aov_result = welch_test(
    aov_treatment,
    aov_control
)

# -----------------------------------------------------
# 14. MARGIN PER ASSIGNED USER TEST
# Includes zero-order customers.
# -----------------------------------------------------

margin_result = welch_test(
    treatment["contribution_margin"],
    control["contribution_margin"]
)

# -----------------------------------------------------
# 14A. VARIABLE MARGIN PER ASSIGNED USER TEST
# Excludes fixed store overhead; includes linked refunds.
# -----------------------------------------------------

variable_margin_by_customer = (
    night_delivered.groupby("customer_id")["variable_margin"]
    .sum()
)

user_metrics["variable_contribution_margin"] = (
    user_metrics["customer_id"]
    .map(variable_margin_by_customer)
    .fillna(0)
    +
    user_metrics["customer_id"]
    .map(refund_adjustments)
    .fillna(0)
)

treatment_variable_margin = user_metrics.loc[
    user_metrics["experiment_group"] == "free_delivery",
    "variable_contribution_margin"
]

control_variable_margin = user_metrics.loc[
    user_metrics["experiment_group"] == "control",
    "variable_contribution_margin"
]

variable_margin_result = welch_test(
    treatment_variable_margin,
    control_variable_margin
)


statistics = pd.DataFrame([
    {
        "metric": "Placed conversion",
        "treatment_minus_control":
            placed_conversion_result["difference"] * 100,
        "ci_lower": placed_conversion_result["ci_lower"] * 100,
        "ci_upper": placed_conversion_result["ci_upper"] * 100,
        "p_value": placed_conversion_result["p_value"],
        "unit": "percentage points"
    },
    {
        "metric": "Delivered conversion",
        "treatment_minus_control":
            delivered_conversion_result["difference"] * 100,
        "ci_lower": delivered_conversion_result["ci_lower"] * 100,
        "ci_upper": delivered_conversion_result["ci_upper"] * 100,
        "p_value": delivered_conversion_result["p_value"],
        "unit": "percentage points"
    },
    {
        "metric": "Night delivered orders per assigned user",
        "treatment_minus_control": frequency_result["difference"],
        "ci_lower": frequency_result["ci_lower"],
        "ci_upper": frequency_result["ci_upper"],
        "p_value": frequency_result["p_value"],
        "unit": "orders/user"
    },
    {
        "metric": "Customer average AOV",
        "treatment_minus_control": aov_result["difference"],
        "ci_lower": aov_result["ci_lower"],
        "ci_upper": aov_result["ci_upper"],
        "p_value": aov_result["p_value"],
        "unit": "INR"
    },
        {
        "metric": "Contribution margin per assigned user",
        "treatment_minus_control": margin_result["difference"],
        "ci_lower": margin_result["ci_lower"],
        "ci_upper": margin_result["ci_upper"],
        "p_value": margin_result["p_value"],
        "unit": "INR"
    },
    {
        "metric": "Variable contribution margin per assigned user",
        "treatment_minus_control": variable_margin_result["difference"],
        "ci_lower": variable_margin_result["ci_lower"],
        "ci_upper": variable_margin_result["ci_upper"],
        "p_value": variable_margin_result["p_value"],
        "unit": "INR"
    }
])

statistics["significant_at_5pct"] = (
    statistics["p_value"] < 0.05
)


# -----------------------------------------------------
# 15. PRINT STATISTICAL RESULTS
# -----------------------------------------------------

print("\n===== 5. STATISTICAL TESTS =====")
print(statistics.round(5).to_string(index=False))

# -----------------------------------------------------
# 16. WEEKLY NOVELTY ANALYSIS
# -----------------------------------------------------

night_delivered["week_start"] = (
    night_delivered["created_at_ist"].dt.normalize()
    - pd.to_timedelta(
        night_delivered["created_at_ist"].dt.dayofweek,
        unit="D"
    )
)

weekly_orders = (
    night_delivered.groupby(
        ["week_start", "experiment_group"]
    )
    .agg(
        orders=("order_id", "count"),
        active_customers=("customer_id", "nunique")
    )
    .reset_index()
)

weekly_pivot = weekly_orders.pivot(
    index="week_start",
    columns="experiment_group",
    values="orders"
).fillna(0)

weekly_pivot["control_per_user"] = (
    weekly_pivot.get("control", 0) / n_control
)

weekly_pivot["free_delivery_per_user"] = (
    weekly_pivot.get("free_delivery", 0) / n_treatment
)

weekly_pivot["lift_pct"] = (
    (
        weekly_pivot["free_delivery_per_user"]
        / weekly_pivot["control_per_user"]
    ) - 1
) * 100

weekly_pivot = weekly_pivot.reset_index()

print("\n===== 6. WEEKLY NOVELTY ANALYSIS =====")
print(weekly_pivot.round(4).to_string(index=False))

# -----------------------------------------------------
# 17. RANDOMIZATION PRE-PERIOD CHECK
# -----------------------------------------------------

pre_orders = orders.merge(
    assignments[["customer_id", "experiment_group", "assigned_at"]],
    on="customer_id",
    how="inner",
    validate="many_to_one"
)

pre_orders = pre_orders[
    (pre_orders["status"] == "DELIVERED")
    & (pre_orders["created_at_ist"] < pre_orders["assigned_at"])
]

pre_counts = pre_orders.groupby("customer_id").size()

user_metrics["pre_assignment_delivered_orders"] = (
    user_metrics["customer_id"]
    .map(pre_counts)
    .fillna(0)
)

pre_result = welch_test(
    treatment["pre_assignment_delivered_orders"]
    if "pre_assignment_delivered_orders" in treatment else
    user_metrics.loc[
        user_metrics["experiment_group"] == "free_delivery",
        "pre_assignment_delivered_orders"
    ],
    user_metrics.loc[
        user_metrics["experiment_group"] == "control",
        "pre_assignment_delivered_orders"
    ]
)

print("\n===== 7. PRE-PERIOD BALANCE =====")
print(
    user_metrics.groupby("experiment_group")
    ["pre_assignment_delivered_orders"]
    .mean()
    .round(5)
)

print("Pre-period purchase frequency p-value:",
      round(pre_result["p_value"], 5))

# -----------------------------------------------------
# 18. SAVE OUTPUTS
# -----------------------------------------------------

OUTPUT = ROOT / "outputs"
OUTPUT.mkdir(exist_ok=True)

group_summary.to_csv(
    OUTPUT / "m4_group_summary.csv",
    index=False
)

statistics.to_csv(
    OUTPUT / "m4_statistical_tests.csv",
    index=False
)

weekly_pivot.to_csv(
    OUTPUT / "m4_weekly_novelty.csv",
    index=False
)

city_table.to_csv(
    OUTPUT / "m4_randomization_city_balance.csv"
)

delivery_fee_summary.to_csv(
    OUTPUT / "m4_delivery_fee_validation.csv",
    index=False
)

user_metrics.to_csv(
    OUTPUT / "m4_customer_level_metrics.csv",
    index=False
)

print("\n===== M4 ANALYSIS COMPLETED =====")
print("Outputs saved in:", OUTPUT)
