
import pandas as pd
import json
import os

print("===== ZIPPTO DATA CLEANING =====")

# --------------------------------------------------
# 1. LOAD RAW DATA
# --------------------------------------------------

input_file = "data/raw/orders.csv"
output_folder = "data/processed"

os.makedirs(output_folder, exist_ok=True)

df = pd.read_csv(input_file)

original_rows = len(df)

print("Original rows:", original_rows)


# --------------------------------------------------
# 2. REMOVE EXACT DUPLICATE ROWS
# --------------------------------------------------

exact_duplicates = int(df.duplicated().sum())

df = df.drop_duplicates().copy()

rows_after_exact_dedup = len(df)

print("Exact duplicate rows removed:", exact_duplicates)
print("Rows after exact deduplication:", rows_after_exact_dedup)


# --------------------------------------------------
# 3. STANDARDIZE CITY NAMES
# --------------------------------------------------

city_mapping = {
    "mumbai": "Mumbai",
    "bombay": "Mumbai",

    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "bengaluru": "Bengaluru",

    "gurgaon": "Gurugram",
    "gurugram": "Gurugram",

    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad"
}

df["city"] = (
    df["city"]
    .astype("string")
    .str.strip()
    .str.lower()
    .map(city_mapping)
)

unmapped_cities = int(df["city"].isna().sum())

print("Unmapped city rows:", unmapped_cities)


# --------------------------------------------------
# 4. STANDARDIZE TIMESTAMPS TO IST
# --------------------------------------------------
# Assumption based on duplicate-order investigation:
# app timestamps are already IST but timezone-naive.
# legacy_pos timestamps are UTC (marked with Z).

app_mask = df["source_system"].eq("app")
legacy_mask = df["source_system"].eq("legacy_pos")

# Create an empty timezone-naive datetime column
df["created_at_ist"] = pd.Series(
    pd.NaT,
    index=df.index,
    dtype="datetime64[ns]"
)

# App timestamps: interpret as IST
app_time = pd.to_datetime(
    df.loc[app_mask, "created_at"],
    errors="coerce"
)

app_time = app_time.dt.tz_localize(
    "Asia/Kolkata",
    ambiguous="NaT",
    nonexistent="NaT"
)

# Legacy POS timestamps: convert UTC to IST
legacy_time = pd.to_datetime(
    df.loc[legacy_mask, "created_at"],
    utc=True,
    errors="coerce"
)

legacy_time = legacy_time.dt.tz_convert("Asia/Kolkata")

# Remove timezone information after conversion.
# Both columns now contain IST clock time.
df.loc[app_mask, "created_at_ist"] = (
    app_time.dt.tz_localize(None)
)

df.loc[legacy_mask, "created_at_ist"] = (
    legacy_time.dt.tz_localize(None)
)

missing_timestamps = int(
    df["created_at_ist"].isna().sum()
)

print("Missing parsed timestamps:", missing_timestamps)


# --------------------------------------------------
# 5. HANDLE DUPLICATE ORDER IDs
# --------------------------------------------------

duplicate_mask = df["order_id"].duplicated(keep=False)

duplicate_records_before = int(duplicate_mask.sum())

duplicate_ids_before = int(
    df.loc[duplicate_mask, "order_id"].nunique()
)

print("Rows involved in duplicate order IDs:", duplicate_records_before)
print("Unique duplicate order IDs:", duplicate_ids_before)

# Prefer app record when both app and legacy records exist.
# Keep one record per order_id.
df["_source_priority"] = (
    df["source_system"]
    .map({"app": 0, "legacy_pos": 1})
    .fillna(2)
)

df = df.sort_values(
    ["order_id", "_source_priority"]
)

rows_before_order_dedup = len(df)

df = df.drop_duplicates(
    subset=["order_id"],
    keep="first"
).copy()

duplicate_order_records_removed = (
    rows_before_order_dedup - len(df)
)

df = df.drop(columns=["_source_priority"])

remaining_duplicate_ids = int(
    df["order_id"].duplicated().sum()
)

print(
    "Duplicate order records removed:",
    duplicate_order_records_removed
)

print(
    "Remaining duplicate order IDs:",
    remaining_duplicate_ids
)


# --------------------------------------------------
# 6. REMOVE TEST ORDERS
# --------------------------------------------------

df["is_test"] = (
    df["is_test"]
    .astype(str)
    .str.strip()
    .str.lower()
    .map({
        "true": True,
        "false": False,
        "1": True,
        "0": False
    })
)

invalid_test_flags = int(df["is_test"].isna().sum())

print("Invalid test flags:", invalid_test_flags)

test_orders_removed = int(
    df["is_test"].eq(True).sum()
)

df = df.loc[df["is_test"].eq(False)].copy()

print("Test orders removed:", test_orders_removed)


# --------------------------------------------------
# 7. CREATE DATE, HOUR AND WEEK COLUMNS
# --------------------------------------------------

df["order_date"] = df["created_at_ist"].dt.date

df["order_hour"] = df["created_at_ist"].dt.hour

df["week"] = (
    df["created_at_ist"]
    .dt.to_period("W")
    .astype(str)
)

def get_hour_band(hour):
    if pd.isna(hour):
        return "Unknown"
    elif 0 <= hour < 4:
        return "Night (00-04)"
    elif 4 <= hour < 12:
        return "Morning (04-12)"
    elif 12 <= hour < 17:
        return "Afternoon (12-17)"
    else:
        return "Evening (17-24)"

df["hour_band"] = df["order_hour"].apply(get_hour_band)


# --------------------------------------------------
# 8. CREATE ORDER STATUS FLAGS
# --------------------------------------------------

df["is_refund"] = df["status"].eq("REFUNDED")

df["is_delivered"] = df["status"].eq("DELIVERED")

df["is_cancelled"] = df["status"].eq("CANCELLED")


# --------------------------------------------------
# 9. SAVE CLEANED DATA
# --------------------------------------------------

output_file = os.path.join(
    output_folder,
    "clean_orders.csv"
)

df.to_csv(
    output_file,
    index=False
)

print("\nCleaned data saved:", output_file)


# --------------------------------------------------
# 10. CREATE DATA QUALITY AUDIT REPORT
# --------------------------------------------------

audit = {
    "original_rows": int(original_rows),

    "exact_duplicates_removed": int(exact_duplicates),

    "rows_after_exact_deduplication": int(
        rows_after_exact_dedup
    ),

    "unmapped_city_rows": int(unmapped_cities),

    "missing_parsed_timestamps": int(
        missing_timestamps
    ),

    "duplicate_order_ids_before_cleaning": int(
        duplicate_ids_before
    ),

    "duplicate_order_records_before_cleaning": int(
        duplicate_records_before
    ),

    "duplicate_order_records_removed": int(
        duplicate_order_records_removed
    ),

    "remaining_duplicate_order_ids": int(
        remaining_duplicate_ids
    ),

    "invalid_test_flags": int(invalid_test_flags),

    "test_orders_removed": int(test_orders_removed),

    "final_rows": int(len(df)),

    "refund_rows_retained": int(
        df["is_refund"].sum()
    ),

    "cancelled_rows_retained": int(
        df["is_cancelled"].sum()
    ),

    "delivered_rows_retained": int(
        df["is_delivered"].sum()
    ),

    "final_city_counts": {
        str(k): int(v)
        for k, v in df["city"].value_counts().items()
    }
}

audit_file = os.path.join(
    output_folder,
    "data_quality_audit.json"
)

with open(
    audit_file,
    "w",
    encoding="utf-8"
) as f:
    json.dump(
        audit,
        f,
        indent=4,
        ensure_ascii=False
    )

print("Audit report saved:", audit_file)


# --------------------------------------------------
# 11. FINAL SUMMARY
# --------------------------------------------------

print("\n===== FINAL CLEANING SUMMARY =====")

print("Original rows:", original_rows)
print("Exact duplicates removed:", exact_duplicates)
print("Duplicate order records removed:", duplicate_order_records_removed)
print("Test orders removed:", test_orders_removed)
print("Final cleaned rows:", len(df))

print("\nFinal status counts:")
print(df["status"].value_counts(dropna=False))

print("\nFinal city counts:")
print(df["city"].value_counts(dropna=False))

print("\n===== DATA CLEANING COMPLETED =====")
