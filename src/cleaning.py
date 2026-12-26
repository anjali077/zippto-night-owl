# LOADNG THE DATASET
import pandas as pd

df = pd.read_csv("data/raw/orders.csv")

# ORIGINAL DATA
print("Total raw rows:", len(df))
print("Total columns:", len(df.columns))

# DETECTING DUPLICATES
duplicates = df.duplicated().sum()
print("Exact duplicate rows:", duplicates)

# REMOVING DUPLICATES
df = df.drop_duplicates()
print("Rows after removing exact duplicates:", len(df))

#INSPECTING CITY NAMES
print("\nCity names before cleaning:")
print(df["city"].value_counts())

# CREATING CITY MAPPING
city_mapping = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad"
}

old_city = df["city"].copy()

# STANDARDIZE CITY NAMES
df["city"] = df["city"].str.strip().str.lower().map(city_mapping)

city_fixed = (old_city != df["city"]).sum()

print("\nCity rows corrected:", city_fixed)

print("\nCity names after cleaning:")
print(df["city"].value_counts())

print("Unmapped cities:", df["city"].isnull().sum())

# INSPECTING TIMESTAMP
print("\nTimestamp sources:")
print(df["source_system"].value_counts())

print("\nTimestamp samples:")
print(df[["created_at", "source_system"]].head(10))

# IDENTIFYING UTC RECORDS
utc_mask = df["source_system"] == "legacy_pos"

print("\nUTC rows after exact deduplication:", utc_mask.sum())

# CONVERTING TIMESTAMPS
df["created_at_ist"] = pd.to_datetime(
    df["created_at"],
    format="mixed",
    utc=True
).dt.tz_localize(None)

df.loc[utc_mask, "created_at_ist"] += pd.Timedelta(
    hours=5, minutes=30
)

# VALIDATING CONVERTED TIMESTAMPS
print("\nConverted timestamp samples:")

print(
    df[["created_at", "source_system", "created_at_ist"]]
    .head(10)
)

print("\nMissing converted timestamps:")
print(df["created_at_ist"].isnull().sum())

print("\nTotal rows:", len(df))

# DETECTING REPEATED ORDER IDs
hidden_duplicates = df.duplicated(
    subset=["order_id"]
).sum()

print("\nRepeated order IDs:", hidden_duplicates)

# INSPECTING THE DUPLICATED TRANSACTIONS
duplicate_orders = df[
    df.duplicated(subset=["order_id"], keep=False)
]

print("\nSample duplicate transactions:")

print(
    duplicate_orders[
        ["order_id", "city", "created_at_ist", "gmv"]
    ].sort_values("order_id").head(10)
)

# REMOVING OBSOLETE COLUMNS
df = df.drop(
    columns=["created_at", "source_system"]
)

# REMOVING NORMALIZED DUPLICATES
before = len(df)

df = df.drop_duplicates()

normalized_duplicates = before - len(df)

print("\nHidden duplicates removed:", normalized_duplicates)

print(
    "Total duplicates removed:",
    duplicates + normalized_duplicates
)

print("Remaining rows:", len(df))

print(
    "Remaining repeated order IDs:",
    df["order_id"].duplicated().sum()
)

# VALIDATING THE RESULTS
assert df["order_id"].is_unique, \
    "Conflicting order IDs still exist"

print("Validation passed: All order IDs are unique.")

# INSPECTING TEST ORDERS
print("\nTest order distribution:")
print(df["is_test"].value_counts())

# EXAMINE SAMPLE TEST ORDERS
test_orders = df[df["is_test"] == True]

print("\nSample test orders:")

print(
    test_orders[
        ["order_id", "customer_id", "gmv", "is_test"]
    ].head()
)

# REMOVING TEST ORDERS
test_count = df["is_test"].sum()

df = df[df["is_test"] == False].copy()

print("\nTest orders removed:", test_count)
print("Remaining rows:", len(df))

# VALIDATE
assert df["is_test"].sum() == 0

print("Validation passed: No test orders remain.")


# INSPECTING ORDER STATUES
print("\nOrder status distribution:")
print(df["status"].value_counts())

# EXTRACTING REFUND RECORDS
refunds = df[df["status"] == "REFUNDED"].copy()

print("\nTotal refund records:", len(refunds))

print(
    refunds[["order_id", "status", "gmv"]].head()
)

# IDENTIFYING ORIGINAL IDs
refunds["original_order_id"] = (
    refunds["order_id"].str.replace(r"-R$", "", regex=True)
)

# CALCULATING REFUND AMOUNTS
refunds["refund_amount"] = -refunds["gmv"]

refund_summary = refunds.groupby(
    "original_order_id"
)["refund_amount"].sum().reset_index()

print("\nRefund summary:")
print(refund_summary.head())

# FILTERING DELIVERED ORDERS
delivered = df[df["status"] == "DELIVERED"].copy()

print("\nTotal delivered orders:", len(delivered))

# VALIDATING REFUND RELATIONSHIPS
unmatched_refunds = refunds[
    ~refunds["original_order_id"].isin(
        delivered["order_id"]
    )
]

print("Unmatched refunds:", len(unmatched_refunds))

assert len(unmatched_refunds) == 0

# MERGING DELIVERY AND REFUND RECORDS
delivered = delivered.merge(
    refund_summary,
    left_on="order_id",
    right_on="original_order_id",
    how="left",
    validate="one_to_one"
)

# MISSINF REFUND VALUES
delivered["refund_amount"] = (
    delivered["refund_amount"].fillna(0)
)

# CALCULATING NET GMV
delivered["net_gmv"] = (
    delivered["gmv"] - delivered["refund_amount"]
)

delivered = delivered.drop(
    columns=["original_order_id"]
)

print("\nNet GMV sample:")

print(
    delivered[
        ["order_id", "gmv", "refund_amount", "net_gmv"]
    ].head(10)
)

# VALIDATING FINAL RESULTS
assert len(delivered) == 316981

assert delivered["order_id"].is_unique

assert (
    delivered["refund_amount"] <= delivered["gmv"]
).all()

print("\nFinal delivered orders:", len(delivered))

print("Validation passed.")

# DATE AND HOUR
delivered["order_date"] = delivered["created_at_ist"].dt.date

delivered["order_hour"] = delivered["created_at_ist"].dt.hour

# NIGHT AND DAY ORDERS
delivered["hour_band"] = delivered["order_hour"].apply(
    lambda hour: "Night" if hour < 4 else "Day"
)

# POST-LUNCH ORDERS
launch_date = pd.Timestamp("2026-09-28")

delivered["since_launch"] = (
    delivered["created_at_ist"] >= launch_date
)

# CALCULATING ON-TIME DELIVERY
delivered["on_time"] = (
    delivered["delivered_minutes"] <=
    delivered["promised_minutes"]
)

# WEEKLY CLASSIFICATION
start_date = pd.Timestamp("2026-08-03")

delivered["study_week"] = (
    (delivered["created_at_ist"] - start_date)
    .dt.days // 7
) + 1

# VALIDATE THE CLEANED DATASET
post_launch = delivered[
    delivered["since_launch"]
]

print("\nPost-launch orders:", len(post_launch))

print("\nPost-launch hour bands:")
print(post_launch["hour_band"].value_counts())

print("\nStudy weeks:")
print(delivered["study_week"].value_counts().sort_index())

print("\nMissing values:")
print(delivered.isnull().sum())

# SAVING THE CLEANED DATASET
from pathlib import Path

Path("data/processed").mkdir(
    parents=True,
    exist_ok=True
)

delivered.to_csv(
    "data/processed/cleaned_orders.csv",
    index=False
)

print("\nCleaned dataset saved successfully!")

# GENERATE THE DATA QUALITY AUDIT REPORT 
raw = pd.read_csv("data/raw/orders.csv")

audit = pd.DataFrame({
    "issue": [
        "Exact duplicates",
        "Hidden duplicates",
        "City spellings",
        "UTC timestamps",
        "Test orders",
        "Cancelled orders",
        "Refund transactions"
    ],

    "rows_affected": [
        duplicates,
        normalized_duplicates,
        city_fixed,
        (raw["source_system"] == "legacy_pos").sum(),
        test_count,
        (df["status"] == "CANCELLED").sum(),
        len(refunds)
    ],

    "fix": [
        "Removed identical rows",
        "Normalized and deduplicated",
        "Standardized city names after exact deduplication",
        "Converted UTC timestamps to IST",
        "Excluded flagged test orders",
        "Excluded cancelled orders",
        "Reconciled with original orders"
    ]
})

Path("reports").mkdir(exist_ok=True)

audit.to_csv(
    "reports/data_quality_report.csv",
    index=False
)

print("\nData quality audit:")
print(audit.to_string(index=False))
