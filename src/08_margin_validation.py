
import pandas as pd

df = pd.read_csv("data/processed/order_level_margin.csv")

print("===== STATUS VALIDATION =====")

print("\n1. ORDER COUNTS BY STATUS")
print(df["status"].value_counts())

print("\n2. GMV BY STATUS")
print(
    df.groupby("status")
    .agg(
        orders=("order_id", "count"),
        total_gmv=("gmv", "sum"),
        total_discount=("discount", "sum"),
        total_delivery_fee=("delivery_fee", "sum"),
        net_revenue=("net_revenue", "sum"),
        contribution_margin=("contribution_margin", "sum")
    )
    .round(2)
    .to_string()
)

print("\n3. STATUS BREAKDOWN AT 4 AM AND 5 AM")
print(
    df[df["order_hour"].isin([4, 5])]
    .groupby(["order_hour", "status"])
    .agg(
        orders=("order_id", "count"),
        total_gmv=("gmv", "sum"),
        net_revenue=("net_revenue", "sum")
    )
    .round(2)
    .to_string()
)

print("\n4. NEGATIVE GMV BY STATUS")
print(
    df[df["gmv"] < 0]
    .groupby("status")
    .agg(
        negative_gmv_rows=("order_id", "count"),
        total_negative_gmv=("gmv", "sum")
    )
    .round(2)
    .to_string()
)

print("\n===== VALIDATION COMPLETED =====")
