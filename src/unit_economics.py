# IMPORT LIBRARIES AND LOAD DATA
import pandas as pd
import json

df = pd.read_csv("data/processed/cleaned_orders.csv")

stores = pd.read_csv("data/raw/stores.csv")

rider_cost = pd.read_csv(
    "data/raw/cost_rider_by_hour.csv"
)

with open("data/raw/cost_sheet.json", "r") as file:
    costs = json.load(file)

print("Total cleaned orders:", len(df))
print("\nCost sheet:")
print(costs)

# EXTRACTING COST PARAMETERS
gross_margin = costs["gross_margin_on_goods"]

packaging_cost = costs["packaging_cost_per_order"]

night_store_cost = costs[
    "night_store_cost_per_store_per_night_inr"
]

print("\nGross margin:", gross_margin)
print("Packaging cost:", packaging_cost)
print("Night store cost:", night_store_cost)

# CALCULATING NET REVENUE
df["net_revenue"] = (
    gross_margin * (df["gmv"] - df["discount"])
    + df["delivery_fee"]
)

print("\nNet revenue sample:")

print(
    df[
        ["gmv", "discount", "delivery_fee", "net_revenue"]
    ].head()
)

# CALCULATING RIDER AND PACKING COSTS
df = df.merge(
    rider_cost,
    left_on="order_hour",
    right_on="hour",
    how="left",
    validate="many_to_one"
)

df["packaging_cost"] = packaging_cost

assert df["rider_cost_per_order"].notnull().all()

print("\nCost sample:")

print(
    df[
        [
            "order_hour",
            "rider_cost_per_order",
            "packaging_cost"
        ]
    ].head()
)

# CALCULATING CONTRIBUTION BEFORE FIXED STORE COSTS
df["variable_margin"] = (
    df["net_revenue"]
    - df["rider_cost_per_order"]
    - df["packaging_cost"]
)

print("\nVariable margin sample:")

print(
    df[
        [
            "net_revenue",
            "rider_cost_per_order",
            "packaging_cost",
            "variable_margin"
        ]
    ].head()
)

# IDENTIFY NIGHT ENABLED STORES
night_stores = stores[
    stores["night_enabled"] == True
].copy()

print("\nNight-enabled stores:", len(night_stores))

print("\nNight stores by city:")
print(night_stores["city"].value_counts())

# CREATING OPERATIONAL NIGHTS
night_dates = pd.date_range(
    start="2026-09-28",
    end="2026-11-22",
    freq="D"
)

print("\nTotal operational nights:", len(night_dates))

# CREATING A STORE NIGHT CALENDAR
calendar = pd.DataFrame({
    "order_date": night_dates
})

store_nights = night_stores[
    ["store_id", "city"]
].merge(
    calendar,
    how="cross"
)

print("\nTotal store-nights:", len(store_nights))

# CALCULATING TOTAL FIXED STORE COSTS
store_nights["fixed_cost"] = night_store_cost

total_fixed_cost = store_nights["fixed_cost"].sum()

print("\nTotal night store cost:", total_fixed_cost)

# COUNTING ORDERS FOR EACH STORE NIGHT 
df["order_date"] = pd.to_datetime(df["order_date"])

# POST LUNCH NIGHT ORDERS
night_orders = df[
    (df["since_launch"] == True) &
    (df["hour_band"] == "Night")
].copy()

night_counts = night_orders.groupby(
    ["store_id", "order_date"]
).size().reset_index(name="night_order_count")

# IDENTIFYING EMPTY STORE NIGHTS
store_nights = store_nights.merge(
    night_counts,
    on=["store_id", "order_date"],
    how="left"
)

store_nights["night_order_count"] = (
    store_nights["night_order_count"]
    .fillna(0)
    .astype(int)
)

empty_nights = store_nights[
    store_nights["night_order_count"] == 0
]

print("\nEmpty store-nights:", len(empty_nights))

# ALLOCATING STORE COST PER ORDER 
store_nights["store_cost_per_order"] = (
    store_nights["fixed_cost"] /
    store_nights["night_order_count"].replace(0, float("nan"))
)

# MERGING ALLOCATED STORE COSTS
df = df.merge(
    store_nights[
        ["store_id", "order_date", "store_cost_per_order"]
    ],
    on=["store_id", "order_date"],
    how="left",
    validate="many_to_one"
)

df.loc[
    (df["hour_band"] != "Night") |
    (df["since_launch"] == False),
    "store_cost_per_order"
] = 0

df["store_cost_per_order"] = (
    df["store_cost_per_order"].fillna(0)
)

# CALCULATING FINAL CONTRIBUTION MARGIN
df["contribution_margin"] = (
    df["variable_margin"]
    - df["store_cost_per_order"]
)

unallocated_store_cost = empty_nights["fixed_cost"].sum()

print("\nUnallocated store cost:", unallocated_store_cost)

print(
    "Allocated store cost:",
    df["store_cost_per_order"].sum()
)

# VALIDATE ALL FIXED COSTS 
import numpy as np

assert np.isclose(
    df["store_cost_per_order"].sum()
    + unallocated_store_cost,
    total_fixed_cost
)

print("Store cost reconciliation passed.")

# COMPARING NIGHT AND DAY PROFIT
post_launch = df[df["since_launch"] == True]

profitability = post_launch.groupby(
    "hour_band"
).agg(
    orders=("order_id", "count"),
    total_margin=("contribution_margin", "sum")
)

# Include any fixed costs from nights without orders
profitability.loc["Night", "total_margin"] -= (
    unallocated_store_cost
)

profitability["margin_per_order"] = (
    profitability["total_margin"] /
    profitability["orders"]
)

print("\nProfitability analysis:")
print(profitability)

# CITY-WISE PROFIT
city_profitability = post_launch.groupby(
    ["city", "hour_band"]
).agg(
    orders=("order_id", "count"),
    total_gmv=("gmv", "sum"),
    net_revenue=("net_revenue", "sum"),
    rider_cost=("rider_cost_per_order", "sum"),
    packaging_cost=("packaging_cost", "sum"),
    store_cost=("store_cost_per_order", "sum"),
    total_margin=("contribution_margin", "sum")
).reset_index()

# UNALLOCATED FIXED COSTS
empty_cost_by_city = empty_nights.groupby(
    "city"
)["fixed_cost"].sum()

night_mask = city_profitability["hour_band"] == "Night"

city_profitability.loc[night_mask, "total_margin"] -= (
    city_profitability.loc[night_mask, "city"]
    .map(empty_cost_by_city)
    .fillna(0)
)

city_profitability.loc[night_mask, "store_cost"] += (
    city_profitability.loc[night_mask, "city"]
    .map(empty_cost_by_city)
    .fillna(0)
)

# CALCULATE MARGIN PER ORDER
city_profitability["margin_per_order"] = (
    city_profitability["total_margin"] /
    city_profitability["orders"]
)

print("\nCity-wise profitability:")
print(city_profitability.to_string(index=False))

# IDENTIFYING MOST LOSS MAKING CITY AT NIGHT 
night_city_profitability = city_profitability[
    city_profitability["hour_band"] == "Night"
].sort_values("margin_per_order")

print("\nNight profitability ranking:")

print(
    night_city_profitability[
        ["city", "orders", "margin_per_order"]
    ]
)

# HOURLY PROFIT ANALYSIS
hourly_profitability = post_launch.groupby(
    "order_hour"
).agg(
    orders=("order_id", "count"),
    gmv=("gmv", "sum"),
    net_revenue=("net_revenue", "sum"),
    rider_cost=("rider_cost_per_order", "sum"),
    packaging_cost=("packaging_cost", "sum"),
    store_cost=("store_cost_per_order", "sum"),
    total_margin=("contribution_margin", "sum")
).reset_index()

hourly_profitability["margin_per_order"] = (
    hourly_profitability["total_margin"] /
    hourly_profitability["orders"]
)

print("\nHourly profitability:")
print(hourly_profitability.to_string(index=False))

# VISUALIZE HOURLY MARGIN
import matplotlib.pyplot as plt

colors = [
    "red" if margin < 0 else "green"
    for margin in hourly_profitability["margin_per_order"]
]

plt.figure(figsize=(12, 5))

plt.bar(
    hourly_profitability["order_hour"],
    hourly_profitability["margin_per_order"],
    color=colors
)

plt.axhline(0, color="black", linestyle="--")

plt.axvspan(-0.5, 3.5, color="purple", alpha=0.08)

plt.title("Contribution Margin per Order by Hour")
plt.xlabel("Order Hour (IST)")
plt.ylabel("Contribution Margin (INR)")
plt.xticks(range(24))
plt.tight_layout()

plt.savefig(
    "reports/hourly_profitability.png",
    dpi=300
)

plt.show()

# SAVING THE FINANCIAL ANALYSIS
df.to_csv(
    "data/processed/orders_with_economics.csv",
    index=False
)

city_profitability.to_csv(
    "reports/city_profitability.csv",
    index=False
)

hourly_profitability.to_csv(
    "reports/hourly_profitability.csv",
    index=False
)

store_nights.to_csv(
    "reports/store_night_costs.csv",
    index=False
)

profitability.to_csv(
    "reports/day_night_profitability.csv"
)

print("\nUnit economics analysis saved successfully!")