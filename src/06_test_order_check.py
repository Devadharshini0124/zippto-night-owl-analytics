
import pandas as pd

raw = pd.read_csv("data/raw/orders.csv")
clean = pd.read_csv("data/processed/clean_orders.csv")

print("===== TEST ORDER RECONCILIATION =====")

print("\nRAW DATA:")
print("Total rows:", len(raw))
print("Test rows:", raw["is_test"].astype(str).str.lower().eq("true").sum())
print(
    "Unique test order IDs:",
    raw.loc[
        raw["is_test"].astype(str).str.lower().eq("true"),
        "order_id"
    ].nunique()
)

print("\nCLEANED DATA:")
print("Total rows:", len(clean))
print("Test rows remaining:", clean["is_test"].astype(str).str.lower().eq("true").sum())

print("\nDUPLICATE TEST ORDER CHECK:")
raw_test = raw[
    raw["is_test"].astype(str).str.lower().eq("true")
]

print(
    "Test order IDs appearing more than once:",
    raw_test["order_id"].duplicated().sum()
)

print("\n===== CHECK COMPLETED =====")
