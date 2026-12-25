
import pandas as pd

orders = pd.read_csv("data/raw/orders.csv")

print("\n1. DUPLICATE CHECK")
print("Exact duplicate rows:", orders.duplicated().sum())
print("Duplicate order IDs:", orders["order_id"].duplicated().sum())

print("\n2. CITY SPELLINGS")
print("Order cities:")
print(orders["city"].value_counts(dropna=False).to_string())

print("\nCustomer cities:")
customers = pd.read_csv("data/raw/customers.csv")
print(customers["city"].value_counts(dropna=False).to_string())

print("\n3. ORDER STATUS")
print(orders["status"].value_counts(dropna=False).to_string())

print("\n4. TEST ORDERS")
print(orders["is_test"].value_counts(dropna=False).to_string())

print("\n5. REFUND INVESTIGATION")
print("Negative GMV:", (orders["gmv"] < 0).sum())
print("Negative discount:", (orders["discount"] < 0).sum())
print("Negative delivery fee:", (orders["delivery_fee"] < 0).sum())

print("\n6. TIMESTAMP FORMATS")
print(orders["created_at"].head(20).to_string(index=False))

print("\n7. MISSING DELIVERY TIME BY STATUS")
print(
    orders.groupby("status")["delivered_minutes"]
    .agg(["count", "size"])
    .to_string()
)

print("\n8. DUPLICATE ORDER EXAMPLES")
duplicates = orders[
    orders["order_id"].duplicated(keep=False)
]
print(duplicates.head(10).to_string(index=False))

print("\nQUALITY INVESTIGATION COMPLETED")
