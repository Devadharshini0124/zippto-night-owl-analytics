
import pandas as pd

df = pd.read_csv("data/processed/order_level_margin.csv")

cancelled = df[df["status"] == "CANCELLED"].copy()

print("===== CANCELLED ORDER VALIDATION =====")

print("\n1. CANCELLED ORDER FINANCIALS")

print(
    cancelled[
        [
            "order_id",
            "gmv",
            "discount",
            "delivery_fee",
            "net_revenue",
            "rider_cost",
            "packaging_cost",
            "store_cost",
            "contribution_margin"
        ]
    ].head(10).to_string(index=False)
)

print("\n2. CANCELLED ORDER TOTALS")

print(
    cancelled[
        [
            "gmv",
            "discount",
            "delivery_fee",
            "net_revenue",
            "rider_cost",
            "packaging_cost",
            "store_cost",
            "contribution_margin"
        ]
    ].sum().round(2).to_string()
)

print("\n3. CANCELLED ORDERS WITH POSITIVE GMV")

print(
    "Count:",
    (cancelled["gmv"] > 0).sum()
)

print("\n4. CANCELLED ORDERS WITH DELIVERY FEE")

print(
    "Count:",
    (cancelled["delivery_fee"] > 0).sum()
)

print("\n5. CANCELLED ORDERS BY CITY")

print(
    cancelled.groupby("city")
    .agg(
        orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        net_revenue=("net_revenue", "sum"),
        contribution_margin=("contribution_margin", "sum")
    )
    .round(2)
    .to_string()
)

print("\n===== CHECK COMPLETED =====")
