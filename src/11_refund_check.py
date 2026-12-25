
import pandas as pd

df = pd.read_csv("data/processed/order_level_margin.csv")

refunds = df[df["status"] == "REFUNDED"].copy()

print("===== REFUND CHECK =====")

print("\n1. REFUND ROW COUNT")
print(len(refunds))

print("\n2. REFUND DELIVERY MINUTES")
print("Non-missing:", refunds["delivered_minutes"].notna().sum())
print("Missing:", refunds["delivered_minutes"].isna().sum())

print("\n3. REFUND FINANCIAL SUMMARY")
print(
    refunds[
        ["gmv", "discount", "delivery_fee", "net_revenue",
         "rider_cost", "packaging_cost", "store_cost",
         "contribution_margin"]
    ].sum().round(2).to_string()
)

print("\n4. REFUND GMV SUMMARY")
print(refunds["gmv"].describe().round(2))

print("\n5. SAMPLE REFUND ROWS")
print(
    refunds[
        ["order_id", "customer_id", "store_id", "created_at",
         "gmv", "discount", "delivery_fee", "delivered_minutes"]
    ].head(10).to_string(index=False)
)

print("\n===== CHECK COMPLETED =====")

