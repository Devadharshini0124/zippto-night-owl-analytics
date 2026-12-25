
import pandas as pd

df = pd.read_csv("data/processed/order_level_margin.csv")

refunds = df[df["status"] == "REFUNDED"].copy()
originals = df[df["status"] != "REFUNDED"].copy()

# Refund order ID-la irukkura -R suffix remove pannrom
refunds["original_order_id"] = refunds["order_id"].str.replace(
    r"-R$", "", regex=True
)

matches = refunds.merge(
    originals[["order_id", "customer_id", "store_id", "gmv", "status"]],
    left_on="original_order_id",
    right_on="order_id",
    how="left",
    suffixes=("_refund", "_original")
)

print("===== REFUND ORIGINAL ORDER MATCH =====")

print("\nTotal refund rows:", len(refunds))
print("Matched original orders:", matches["order_id_original"].notna().sum())
print("Unmatched refund rows:", matches["order_id_original"].isna().sum())

print("\n===== MATCH STATUS =====")
print(
    matches["status_original"]
    .fillna("NO MATCH")
    .value_counts()
    .to_string()
)

print("\n===== SAMPLE MATCHES =====")
print(
    matches[
        ["order_id_refund", "original_order_id",
         "customer_id_refund", "customer_id_original",
         "gmv_refund", "gmv_original", "status_original"]
    ].head(15).to_string(index=False)
)

print("\n===== CHECK COMPLETED =====")
