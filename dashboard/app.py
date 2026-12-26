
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
# ZIPPTO NIGHT OWL - PREMIUM COMMAND CENTRE UI
# ------------------------------------------------------

px.defaults.template = "plotly_dark"
px.defaults.color_discrete_sequence = [
    "#22D3EE", "#A78BFA", "#34D399",
    "#FBBF24", "#FB7185"
]

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');

:root {
    --bg: #080D19;
    --panel: #111A2B;
    --panel2: #172338;
    --cyan: #22D3EE;
    --purple: #A78BFA;
    --muted: #91A0B8;
}

.stApp {
    background:
        radial-gradient(ellipse at 10% 0%, #142743 0%, transparent 38%),
        radial-gradient(ellipse at 90% 15%, #211B42 0%, transparent 30%),
        var(--bg);
    font-family: 'DM Sans', sans-serif;
}

.block-container {
    max-width: 1550px;
    padding: 2rem 2.5rem 3rem;
}

[data-testid="stSidebar"] {
    background: #0D1525;
    border-right: 1px solid #24334A;
}

[data-testid="stSidebar"] > div {
    padding-top: 2rem;
}

[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] label {
    color: #E2E8F0 !important;
}

h1, h2, h3 {
    color: #F8FAFC !important;
    letter-spacing: -0.6px;
    font-weight: 800 !important;
}

p, label, span {
    font-family: 'DM Sans', sans-serif;
}

[data-testid="stMetric"] {
    background: linear-gradient(145deg, #17263D, #101A2B);
    border: 1px solid #2B405C;
    border-radius: 17px;
    padding: 20px 18px;
    min-height: 125px;
    box-shadow: 0 10px 30px rgba(0,0,0,.20);
    transition: all .2s ease;
}

[data-testid="stMetric"]:hover {
    border-color: #22D3EE;
    transform: translateY(-3px);
    box-shadow: 0 12px 30px rgba(34,211,238,.10);
}

[data-testid="stMetricLabel"] {
    color: #A8B7CD !important;
    font-size: 13px !important;
    font-weight: 600 !important;
}

[data-testid="stMetricValue"] {
    color: #F8FAFC !important;
    font-size: 27px !important;
    font-weight: 800 !important;
}

[data-testid="stMetricDelta"] {
    font-size: 12px !important;
}

.stTabs [data-baseweb="tab-list"] {
    gap: 10px;
    background: #111A2B;
    border: 1px solid #26364D;
    padding: 8px;
    border-radius: 14px;
}

.stTabs [data-baseweb="tab"] {
    background: transparent;
    color: #A8B7CD;
    border-radius: 9px;
    padding: 10px 18px;
    font-weight: 700;
}

.stTabs [aria-selected="true"] {
    background: #1B344B !important;
    color: #22D3EE !important;
}

[data-testid="stDataFrame"] {
    border: 1px solid #2B405C;
    border-radius: 13px;
}

[data-baseweb="select"] > div {
    background: #172338;
    border: 1px solid #334761;
    border-radius: 10px;
}

.stButton button {
    background: linear-gradient(90deg, #0891B2, #6366F1);
    color: white;
    border: 0;
    border-radius: 10px;
    font-weight: 700;
}

hr {
    border-color: #293A51;
}

div[data-testid="stVerticalBlock"] div[data-testid="stHorizontalBlock"] {
    gap: 14px;
}

.zippto-hero {
    background: linear-gradient(115deg, #142A42 0%, #18213D 55%, #29204A 100%);
    border: 1px solid #344B68;
    border-radius: 22px;
    padding: 30px 34px;
    margin: 8px 0 25px 0;
    box-shadow: 0 15px 40px rgba(0,0,0,.22);
}

.zippto-eyebrow {
    color: #22D3EE;
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 2.5px;
    text-transform: uppercase;
}

.zippto-title {
    color: #FFFFFF;
    font-size: 35px;
    font-weight: 800;
    margin: 9px 0;
    letter-spacing: -1.2px;
}

.zippto-subtitle {
    color: #B7C5D9;
    font-size: 14px;
}

.zippto-chip {
    display: inline-block;
    background: #15394A;
    color: #67E8F9;
    border: 1px solid #286176;
    padding: 7px 12px;
    border-radius: 30px;
    font-size: 11px;
    font-weight: 700;
    margin-top: 15px;
}

.section-label {
    color: #22D3EE;
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 2px;
    text-transform: uppercase;
    margin: 8px 0 12px 0;
}

[data-testid="stAlert"] {
    border-radius: 12px;
}

footer {
    visibility: hidden;
}

/* Sticky right-side AI analyst panel */
.st-key-zippto_ai_panel {
    position: sticky;
    top: 1rem;
    align-self: flex-start;
    z-index: 5;
}

</style>
""", unsafe_allow_html=True)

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
            orders["order_date"].dt.day_of_week,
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


st.markdown("""
<div class="zippto-hero">
    <div class="zippto-eyebrow">ZIPPTO • BUSINESS INTELLIGENCE</div>
    <div class="zippto-title">Night Owl Command Centre</div>
    <div class="zippto-subtitle">
        Night-time delivery performance, profitability
        and customer experiment intelligence.
    </div>
    <div class="zippto-chip">
        ● ANALYTICS LIVE &nbsp; | &nbsp; 28 SEP – 23 NOV 2026
    </div>
</div>
""", unsafe_allow_html=True)

st.markdown('<div class="section-label">Performance overview</div>',
            unsafe_allow_html=True)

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

dashboard_col, ai_col = st.columns([2.1, 1], gap="large")

with dashboard_col:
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

        st.plotly_chart(fig, width="stretch")

        fig_gmv = px.bar(
            weekly,
            x="week_label",
            y="gmv",
            title="Weekly GMV",
            labels={"gmv": "GMV (INR)", "week_label": "Week"}
        )

        st.plotly_chart(fig_gmv, width="stretch")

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

        st.plotly_chart(fig_band, width="stretch")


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
            width="stretch",
            hide_index=True
        )

        fig_city = px.bar(
            city_summary,
            x="City",
            y="CM per Order",
            color="City",
            title="Contribution Margin per Order by City"
        )

        st.plotly_chart(fig_city, width="stretch")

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

        st.plotly_chart(fig_hour, width="stretch")


    # ------------------------------------------------------
    # TAB 3 - EXPERIMENT ANALYSIS
    # ------------------------------------------------------

    with tab3:

        st.subheader("Free Delivery vs Control")
        filtered["is_on_time"] = (
            filtered["delivered_minutes"].notna()
            & filtered["promised_minutes"].notna()
            & (
                filtered["delivered_minutes"]
                <= filtered["promised_minutes"]
            )
        )

        experiment = (
            filtered.groupby("experiment_group")
            .agg(
                orders=("order_id", "count"),
                customers=("customer_id", "nunique"),
                gmv=("gmv", "sum"),
                avg_delivery_fee=("delivery_fee", "mean"),
                on_time_orders=("is_on_time", "sum"),
            )
            .reset_index()
        )

        experiment["AOV"] = (
            experiment["gmv"] / experiment["orders"]
        )

        st.dataframe(
            experiment.round(2),
            width="stretch",
            hide_index=True
        )

        # Show pre-computed statistical tests if available.
        stats_file = ROOT / "outputs/m4_statistical_tests.csv"

        if stats_file.exists():

            st.subheader("Experiment Statistical Results")

            stats = pd.read_csv(stats_file)

            st.dataframe(
                stats.round(5),
                width="stretch",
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
                    width="stretch"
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
            width="stretch",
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
# ZIPPTO AI ANALYST - RIGHT SIDE PANEL
# ------------------------------------------------------

from ai_assistant import ask_ollama

with ai_col:
    with st.container(border=True, key="zippto_ai_panel"):
        st.subheader("🤖 Zippto AI Analyst")
        st.caption("Local Qwen 2.5 3B | Dashboard-grounded answers")

        if "zippto_ai_messages" not in st.session_state:
            st.session_state.zippto_ai_messages = []

        # All user and assistant messages stay inside this scrollable area.
        with st.container(height=490, border=True):
            for message in st.session_state.zippto_ai_messages:
                with st.chat_message(message["role"]):
                    st.markdown(message["content"])

        # Input stays below the scrollable history.
        with st.form("zippto_ai_chat_form", clear_on_submit=True):
            user_question = st.text_input(
                "Ask about your dashboard",
                placeholder="e.g. Why is night CM negative?",
                label_visibility="collapsed"
            )
            submitted = st.form_submit_button(
                "Send",
                use_container_width=True
            )

        st.caption("Python-calculated metrics are the source of truth.")

        if submitted and user_question.strip():
            previous_history = st.session_state.zippto_ai_messages[-4:].copy()

            st.session_state.zippto_ai_messages.append({
                "role": "user",
                "content": user_question.strip()
            })

            ai_context = {
                "project": "Zippto Night Owl",
                "currency": "INR",
                "selected_filters": {
                    "cities": city_options,
                    "hour_bands": selected_hours,
                    "weeks": selected_weeks,
                    "experiment_groups": selected_groups
                },
                "metrics": {
                    "delivered_orders": int(total_orders),
                    "gross_merchandise_value": round(float(total_gmv), 2),
                    "refunded_gmv": round(float(total_refund_gmv), 2),
                    "net_gmv": round(float(net_gmv), 2),
                    "average_order_value": round(float(aov), 2),
                    "net_revenue_after_refund_adjustment": round(float(net_revenue), 2),
                    "rider_cost": round(float(rider_cost), 2),
                    "packaging_cost": round(float(packaging_cost), 2),
                    "allocated_night_store_fixed_cost": round(float(total_store_cost), 2),
                    "contribution_margin": round(float(contribution_margin), 2),
                    "contribution_margin_per_order": round(float(cm_per_order), 2),
                    "repeat_customer_rate_pct": round(float(repeat_rate), 2),
                    "on_time_delivery_pct": round(float(on_time_pct), 2),
                    "linked_refund_transactions": int(len(filtered_refunds))
                },
                "metric_definitions": {
                    "repeat_customer_rate": "Percentage of customers with at least two delivered orders in the filtered data.",
                    "on_time_delivery": "Delivered minutes less than or equal to promised minutes.",
                    "contribution_margin": "Net revenue after refund adjustment minus rider cost, packaging cost and allocated night-store fixed cost.",
                    "fixed_cost_allocation": "Night store fixed costs are allocated proportionately to filtered night orders."
                },
                "limitations": [
                    "Use only supplied dashboard metrics.",
                    "Do not independently recalculate financial metrics.",
                    "Do not infer causal effects from descriptive metrics.",
                    "If information is missing, say it is unavailable."
                ]
            }

            try:
                with st.spinner("Qwen is thinking..."):
                    answer = ask_ollama(
                        user_question.strip(),
                        ai_context,
                        previous_history
                    )
            except Exception as error:
                answer = f"AI assistant error: {error}"

            st.session_state.zippto_ai_messages.append({
                "role": "assistant",
                "content": answer
            })

            st.rerun()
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
