
import pandas as pd

df = pd.read_csv(
    "data/processed/order_level_margin_corrected.csv"
)

# Exclude cancelled orders; retain delivered and refund adjustments
valid = df[df["status"].isin(["DELIVERED", "REFUNDED"])].copy()

print("===== DELIVERED + REFUND SCENARIO =====")

print("Included rows:", len(valid))
print("Delivered:", (valid["status"] == "DELIVERED").sum())
print("Refunds:", (valid["status"] == "REFUNDED").sum())

print("\nGMV:", round(valid["gmv"].sum(), 2))
print("Net revenue:", round(valid["net_revenue"].sum(), 2))
print("Rider cost:", round(valid["rider_cost"].sum(), 2))
print("Packaging cost:", round(valid["packaging_cost"].sum(), 2))
print("Store cost:", round(valid["store_cost"].sum(), 2))

cm = valid["contribution_margin"].sum()

print("\nContribution margin:", round(cm, 2))
print("CM per included row:", round(cm / len(valid), 2))

print("\n===== CHECK COMPLETED =====")
