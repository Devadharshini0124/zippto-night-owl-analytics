
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

# ======================================================
# ZIPPTO NIGHT OWL - BUSINESS ANALYTICS DASHBOARD
# ======================================================

ROOT = Path(__file__).resolve().parents[1]
LAUNCH_DATE = pd.Timestamp("2026-09-28")
STORE_COST_PER_NIGHT = 2300.0
GROSS_MARGIN = 0.22
PACKAGING_COST = 7.0

st.set_page_config(
    page_title="Zippto Night Owl Analytics",
    page_icon="🛒",
    layout="wide"
)

# ------------------------------------------------------
# LOAD DATA
# ------------------------------------------------------

@st.cache_data
def load_data():

    order_file = ROOT / "data/processed/order_level_margin_corrected.csv"
    assignment_file = ROOT / "data/raw/experiment_assignment.csv"
    store_file = ROOT / "data/raw/stores.csv"

    required_files = [order_file, assignment_file, store_file]

    for file in required_files:
        if not file.exists():
            raise FileNotFoundError(f"Required file missing: {file}")

    orders = pd.read_csv(order_file)
    assignments = pd.read_csv(assignment_file)
    stores = pd.read_csv(store_file)

    # Parse already-normalised IST timestamps
    orders["created_at_ist"] = pd.to_datetime(
        orders["created_at_ist"],
        format="mixed",
        errors="coerce"
    )

    assignments["assigned_at"] = pd.to_datetime(
        assignments["assigned_at"],
        format="mixed",
        errors="coerce"
    )

    orders["order_date"] = orders["created_at_ist"].dt.normalize()
    orders["order_hour"] = orders["created_at_ist"].dt.hour

    # Numeric conversion
    numeric_cols = [
        "gmv", "discount", "delivery_fee",
        "rider_cost", "packaging_cost",
        "net_revenue", "promised_minutes",
        "delivered_minutes"
    ]

    for col in numeric_cols:
        if col in orders.columns:
            orders[col] = pd.to_numeric(
                orders[col], errors="coerce"
            )

    # Standardise store status
    stores["night_enabled"] = (
        stores["night_enabled"]
        .astype(str)
        .str.lower()
        .map({"true": True, "false": False})
    )

    # Attach experiment assignment
    orders = orders.merge(
        assignments[
            ["customer_id", "experiment_group", "assigned_at"]
        ],
        on="customer_id",
        how="left",
        validate="many_to_one"
    )

    orders["experiment_group"] = (
        orders["experiment_group"].fillna("Unassigned")
    )

    orders["hour_band"] = orders["order_hour"].apply(
        lambda h:
            "Night (00-04)" if 0 <= h < 4
            else "Morning (04-12)" if 4 <= h < 12
            else "Afternoon (12-17)" if 12 <= h < 17
            else "Evening (17-24)"
    )

    orders["week_start"] = (
        orders["order_date"]
        - pd.to_timedelta(
            orders["order_date"].dt.dayofweek,
            unit="D"
        )
    )

    orders["week_label"] = (
        orders["week_start"].dt.strftime("%d %b %Y")
    )

    # Keep delivered orders since launch, and only
    # orders placed after the individual assignment time.
    delivered = orders[
        (orders["status"] == "DELIVERED")
        & (orders["order_date"] >= LAUNCH_DATE)
        & (orders["assigned_at"].notna())
        & (orders["created_at_ist"] >= orders["assigned_at"])
    ].copy()

    # Link refund transactions to their original delivered orders.
    refunds_raw = orders[
        orders["status"] == "REFUNDED"
    ].copy()

    refunds_raw["original_order_id"] = (
        refunds_raw["order_id"]
        .astype(str)
        .str.replace(r"-R$", "", regex=True)
    )

    original_columns = [
        "order_id", "customer_id", "city",
        "order_date", "order_hour", "hour_band",
        "week_start", "week_label", "experiment_group"
    ]

    original_meta = delivered[original_columns].copy()

    refunds = refunds_raw.merge(
        original_meta,
        left_on="original_order_id",
        right_on="order_id",
        how="inner",
        suffixes=("_refund", ""),
        validate="many_to_one"
    )

    refunds["refund_net_revenue"] = (
        GROSS_MARGIN * refunds["gmv"]
    )

    refunds["refunded_gmv"] = refunds["gmv"].abs()

    return delivered, refunds, stores


try:
    delivered_all, refunds_all, stores = load_data()
except Exception as error:
    st.error(f"Unable to load dashboard data: {error}")
    st.stop()


# ------------------------------------------------------
# HEADER
# ------------------------------------------------------

st.title("🛒 Zippto | Night Owl Analytics")

st.caption(
    "Business performance dashboard | "
    "28 September – 23 November 2026 | INR"
)

st.divider()


# ------------------------------------------------------
# SIDEBAR FILTERS
# ------------------------------------------------------

st.sidebar.title("Dashboard Filters")

cities = sorted(delivered_all["city"].dropna().unique())

city_options = st.sidebar.multiselect(
    "Select City",
    cities,
    default=cities
)

hour_options = [
    "Night (00-04)",
    "Morning (04-12)",
    "Afternoon (12-17)",
    "Evening (17-24)"
]

selected_hours = st.sidebar.multiselect(
    "Select Hour Band",
    hour_options,
    default=hour_options
)

week_options = sorted(
    delivered_all["week_label"].dropna().unique()
)

selected_weeks = st.sidebar.multiselect(
    "Select Week",
    week_options,
    default=week_options
)

group_options = sorted(
    delivered_all["experiment_group"].dropna().unique()
)

selected_groups = st.sidebar.multiselect(
    "Select Experiment Group",
    group_options,
    default=group_options
)

if not city_options or not selected_hours or not selected_weeks or not selected_groups:
    st.warning("Please select at least one option in every filter.")
    st.stop()


# ------------------------------------------------------
# APPLY FILTERS
# ------------------------------------------------------

filtered = delivered_all[
    delivered_all["city"].isin(city_options)
    & delivered_all["hour_band"].isin(selected_hours)
    & delivered_all["week_label"].isin(selected_weeks)
    & delivered_all["experiment_group"].isin(selected_groups)
].copy()

# Refund rows must follow their original delivered order's filters.
filtered_refunds = refunds_all[
    refunds_all["city"].isin(city_options)
    & refunds_all["hour_band"].isin(selected_hours)
    & refunds_all["week_label"].isin(selected_weeks)
    & refunds_all["experiment_group"].isin(selected_groups)
].copy()


if filtered.empty:
    st.warning("No delivered orders found for the selected filters.")
    st.stop()


# ------------------------------------------------------
# FIXED NIGHT STORE COST ALLOCATION
# ------------------------------------------------------

# Count actual calendar nights in selected weeks.
max_date = delivered_all["order_date"].max()

selected_week_starts = (
    delivered_all[
        delivered_all["week_label"].isin(selected_weeks)
    ]["week_start"]
    .dropna()
    .unique()
)

selected_dates = set()

for week_start in selected_week_starts:
    start = pd.Timestamp(week_start)

    for offset in range(7):
        day = start + pd.Timedelta(days=offset)

        if LAUNCH_DATE <= day <= max_date:
            selected_dates.add(day)

# Charge fixed cost only when Night is included in the selected hour bands.
store_cost_by_city = {}

if "Night (00-04)" in selected_hours:

    for city in city_options:

        enabled_store_count = stores[
            (stores["city"] == city)
            & (stores["night_enabled"] == True)
        ]["store_id"].nunique()

        full_fixed_cost = (
            enabled_store_count
            * STORE_COST_PER_NIGHT
            * len(selected_dates)
        )

        denominator = (
            delivered_all[
                (delivered_all["city"] == city)
                & (delivered_all["order_date"].isin(selected_dates))
                & (delivered_all["hour_band"] == "Night (00-04)")
            ]
            .shape[0]
        )

        numerator = (
            filtered[
                (filtered["city"] == city)
                & (filtered["hour_band"] == "Night (00-04)")
            ]
            .shape[0]
        )

        share = numerator / denominator if denominator else 0

        store_cost_by_city[city] = full_fixed_cost * share

else:
    store_cost_by_city = {city: 0 for city in city_options}


total_store_cost = sum(store_cost_by_city.values())


# ------------------------------------------------------
# FINANCIAL CALCULATIONS
# ------------------------------------------------------

total_orders = len(filtered)

total_gmv = filtered["gmv"].sum()

total_refund_gmv = filtered_refunds["refunded_gmv"].sum()

net_gmv = total_gmv - total_refund_gmv

aov = (
    total_gmv / total_orders
    if total_orders else 0
)

net_revenue = (
    filtered["net_revenue"].sum()
    + filtered_refunds["refund_net_revenue"].sum()
)

rider_cost = filtered["rider_cost"].sum()

packaging_cost = PACKAGING_COST * total_orders

contribution_margin = (
    net_revenue
    - rider_cost
    - packaging_cost
    - total_store_cost
)

cm_per_order = (
    contribution_margin / total_orders
    if total_orders else 0
)

# Repeat rate among customers with at least one filtered delivered order.
customer_counts = filtered.groupby("customer_id").size()

repeat_rate = (
    (customer_counts >= 2).mean() * 100
    if len(customer_counts) else 0
)

on_time_data = filtered.dropna(
    subset=["delivered_minutes", "promised_minutes"]
)

on_time_pct = (
    (
        on_time_data["delivered_minutes"]
        <= on_time_data["promised_minutes"]
    ).mean() * 100
    if len(on_time_data) else 0
)


# ------------------------------------------------------
# KPI CARDS
# ------------------------------------------------------

st.subheader("Business Performance")

k1, k2, k3, k4, k5, k6 = st.columns(6)

k1.metric("Delivered Orders", f"{total_orders:,}")

k2.metric("GMV", f"₹{total_gmv:,.0f}")

k3.metric("Net GMV", f"₹{net_gmv:,.0f}")

k4.metric("AOV", f"₹{aov:,.2f}")

k5.metric("CM / Order", f"₹{cm_per_order:,.2f}")

k6.metric("On-time %", f"{on_time_pct:.2f}%")

k7, k8 = st.columns(2)

k7.metric("Repeat Rate", f"{repeat_rate:.2f}%")

k8.metric("Total Contribution Margin", f"₹{contribution_margin:,.0f}")


st.divider()


# ------------------------------------------------------
# TABS
# ------------------------------------------------------

tab1, tab2, tab3, tab4 = st.tabs([
    "Overview",
    "City & Hour Analysis",
    "Experiment Analysis",
    "Order Drill-down"
])


# ------------------------------------------------------
# TAB 1 - OVERVIEW
# ------------------------------------------------------

with tab1:

    st.subheader("Weekly Business Trend")

    weekly = (
        filtered.groupby("week_start")
        .agg(
            orders=("order_id", "count"),
            gmv=("gmv", "sum")
        )
        .reset_index()
    )

    weekly["week_label"] = (
        weekly["week_start"].dt.strftime("%d %b")
    )

    fig = px.line(
        weekly,
        x="week_label",
        y="orders",
        markers=True,
        title="Delivered Orders by Week"
    )

    st.plotly_chart(fig, use_container_width=True)

    fig_gmv = px.bar(
        weekly,
        x="week_label",
        y="gmv",
        title="Weekly GMV",
        labels={"gmv": "GMV (INR)", "week_label": "Week"}
    )

    st.plotly_chart(fig_gmv, use_container_width=True)

    st.subheader("Hour Band Performance")

    band_summary = (
        filtered.groupby("hour_band")
        .agg(
            orders=("order_id", "count"),
            gmv=("gmv", "sum")
        )
        .reset_index()
    )

    fig_band = px.bar(
        band_summary,
        x="hour_band",
        y="orders",
        title="Delivered Orders by Hour Band",
        color="hour_band"
    )

    st.plotly_chart(fig_band, use_container_width=True)


# ------------------------------------------------------
# TAB 2 - CITY AND HOUR ANALYSIS
# ------------------------------------------------------

with tab2:

    st.subheader("City-wise Profitability")

    city_rows = []

    for city in city_options:

        subset = filtered[filtered["city"] == city]

        refund_subset = filtered_refunds[
            filtered_refunds["city"] == city
        ]

        orders_count = len(subset)

        revenue = (
            subset["net_revenue"].sum()
            + refund_subset["refund_net_revenue"].sum()
        )

        city_rider = subset["rider_cost"].sum()

        city_packaging = PACKAGING_COST * orders_count

        city_store = store_cost_by_city.get(city, 0)

        margin = (
            revenue
            - city_rider
            - city_packaging
            - city_store
        )

        city_rows.append({
            "City": city,
            "Orders": orders_count,
            "GMV": subset["gmv"].sum(),
            "Store Cost": city_store,
            "Contribution Margin": margin,
            "CM per Order": margin / orders_count if orders_count else 0
        })

    city_summary = pd.DataFrame(city_rows)

    st.dataframe(
        city_summary.round(2),
        use_container_width=True,
        hide_index=True
    )

    fig_city = px.bar(
        city_summary,
        x="City",
        y="CM per Order",
        color="City",
        title="Contribution Margin per Order by City"
    )

    st.plotly_chart(fig_city, use_container_width=True)

    st.subheader("Hour-wise Contribution Margin")

    hour_rows = []

    for band in hour_options:

        subset = filtered[filtered["hour_band"] == band]

        if subset.empty:
            continue

        refund_subset = filtered_refunds[
            filtered_refunds["hour_band"] == band
        ]

        margin = (
            subset["net_revenue"].sum()
            + refund_subset["refund_net_revenue"].sum()
            - subset["rider_cost"].sum()
            - PACKAGING_COST * len(subset)
        )

        if band == "Night (00-04)":
            margin -= total_store_cost

        hour_rows.append({
            "Hour Band": band,
            "Orders": len(subset),
            "CM per Order": margin / len(subset)
        })

    hour_summary = pd.DataFrame(hour_rows)

    fig_hour = px.bar(
        hour_summary,
        x="Hour Band",
        y="CM per Order",
        color="Hour Band",
        title="Hour Band Contribution Margin"
    )

    st.plotly_chart(fig_hour, use_container_width=True)


# ------------------------------------------------------
# TAB 3 - EXPERIMENT ANALYSIS
# ------------------------------------------------------

with tab3:

    st.subheader("Free Delivery vs Control")

    experiment = (
        filtered.groupby("experiment_group")
        .agg(
            orders=("order_id", "count"),
            customers=("customer_id", "nunique"),
            gmv=("gmv", "sum"),
            avg_delivery_fee=("delivery_fee", "mean"),
            on_time_orders=(
                "delivered_minutes",
                lambda s: (
                    s.notna().sum()
                )
            )
        )
        .reset_index()
    )

    experiment["AOV"] = (
        experiment["gmv"] / experiment["orders"]
    )

    st.dataframe(
        experiment.round(2),
        use_container_width=True,
        hide_index=True
    )

    # Show pre-computed statistical tests if available.
    stats_file = ROOT / "outputs/m4_statistical_tests.csv"

    if stats_file.exists():

        st.subheader("Experiment Statistical Results")

        stats = pd.read_csv(stats_file)

        st.dataframe(
            stats.round(5),
            use_container_width=True,
            hide_index=True
        )

    weekly_file = ROOT / "outputs/m4_weekly_novelty.csv"

    if weekly_file.exists():

        st.subheader("Weekly Treatment Lift")

        novelty = pd.read_csv(weekly_file)

        if "lift_pct" in novelty.columns:

            fig_novelty = px.line(
                novelty,
                x="week_start",
                y="lift_pct",
                markers=True,
                title="Weekly Free Delivery Order Lift (%)"
            )

            st.plotly_chart(
                fig_novelty,
                use_container_width=True
            )


# ------------------------------------------------------
# TAB 4 - ORDER DRILL-DOWN
# ------------------------------------------------------

with tab4:

    st.subheader("Delivered Order Details")

    display_columns = [
        "order_id",
        "customer_id",
        "city",
        "created_at_ist",
        "hour_band",
        "experiment_group",
        "status",
        "gmv",
        "discount",
        "delivery_fee",
        "delivered_minutes",
        "promised_minutes",
        "contribution_margin"
    ]

    display_columns = [
        col for col in display_columns
        if col in filtered.columns
    ]

    st.dataframe(
        filtered[display_columns].sort_values(
            "created_at_ist",
            ascending=False
        ),
        use_container_width=True,
        hide_index=True
    )

    order_ids = filtered["order_id"].dropna().astype(str).tolist()

    selected_order = st.selectbox(
        "Select an order for detailed view",
        order_ids
    )

    if selected_order:

        order_detail = filtered[
            filtered["order_id"].astype(str) == selected_order
        ]

        st.subheader(f"Order: {selected_order}")

        st.json(
            order_detail.iloc[0].to_dict()
        )

# ------------------------------------------------------
# FOOTER
# ------------------------------------------------------

st.divider()

st.caption(
    "Zippto Night Owl | Analytics Prototype | "
    "Data: cleaned delivered orders and linked refund adjustments."
)

st.caption(
    "Contribution margin includes fixed night-store cost for selected "
    "calendar nights, allocated proportionately when filtering experiment groups. "
    "Cancelled orders are excluded from delivered-order KPIs."
)
