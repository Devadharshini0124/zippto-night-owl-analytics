
import pandas as pd

df = pd.read_csv("data/processed/order_level_margin.csv")

refunds = df[df["status"] == "REFUNDED"].copy()
originals = df[df["status"] == "DELIVERED"].copy()

refunds["original_order_id"] = refunds["order_id"].str.replace(
    r"-R$", "", regex=True
)

matched = refunds.merge(
    originals[["order_id", "gmv"]],
    left_on="original_order_id",
    right_on="order_id",
    suffixes=("_refund", "_original")
)

matched["refund_amount"] = matched["gmv_refund"].abs()
matched["refund_pct"] = (
    matched["refund_amount"] / matched["gmv_original"] * 100
)

print("===== REFUND AMOUNT VALIDATION =====")

print("\nMatched refunds:", len(matched))
print("Refund amount greater than original GMV:",
      (matched["refund_amount"] > matched["gmv_original"]).sum())
print("Refund equal to original GMV:",
      (matched["refund_amount"] == matched["gmv_original"]).sum())
print("Partial refunds:",
      (matched["refund_amount"] < matched["gmv_original"]).sum())

print("\nRefund percentage summary:")
print(matched["refund_pct"].describe().round(2))

print("\nSample:")
print(
    matched[
        ["original_order_id", "gmv_original",
         "refund_amount", "refund_pct"]
    ].head(10).round(2).to_string(index=False)
)

print("\n===== CHECK COMPLETED =====")
