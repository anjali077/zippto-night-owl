import pandas as pd
from scipy import stats

df = pd.read_csv(
    "data/processed/orders_with_economics.csv"
)

assignment = pd.read_csv(
    "data/raw/experiment_assignment.csv"
)

post = df[df["since_launch"] == True]

night_customers = post[
    post["hour_band"] == "Night"
]["customer_id"].unique()

users = assignment.copy()

users["customer_type"] = users["customer_id"].isin(
    night_customers
).map({
    True: "Night Customers",
    False: "Non-Night Customers"
})

# Count daytime orders after launch
day_counts = post[
    post["hour_band"] == "Day"
].groupby("customer_id").size()

users["day_orders"] = (
    users["customer_id"].map(day_counts).fillna(0)
)

# Count daytime orders before launch
pre_day_counts = df[
    (df["since_launch"] == False) &
    (df["hour_band"] == "Day")
].groupby("customer_id").size()

users["pre_launch_day_orders"] = (
    users["customer_id"]
    .map(pre_day_counts)
    .fillna(0)
)

summary = users.groupby("customer_type").agg(
    customers=("customer_id", "count"),
    pre_launch_day_orders=("pre_launch_day_orders", "mean"),
    post_launch_day_orders=("day_orders", "mean")
).reset_index()

summary["change_in_day_orders"] = (
    summary["post_launch_day_orders"] -
    summary["pre_launch_day_orders"]
)

print("\nDaytime Spillover Analysis:")
print(summary.to_string(index=False))

summary.to_csv(
    "reports/daytime_spillover.csv",
    index=False
)

# Randomized offer effect on daytime frequency
users["day_frequency_change"] = (
    users["day_orders"] -
    users["pre_launch_day_orders"]
)

treatment = users[
    users["experiment_group"] == "free_delivery"
]["day_frequency_change"]

control = users[
    users["experiment_group"] == "control"
]["day_frequency_change"]

test = stats.ttest_ind(
    treatment, control, equal_var=False
)

effect = pd.DataFrame([{
    "treatment_change": treatment.mean(),
    "control_change": control.mean(),
    "difference": treatment.mean() - control.mean(),
    "p_value": test.pvalue
}])

effect.to_csv(
    "reports/daytime_experiment_effect.csv",
    index=False
)

print("\nDaytime Experiment Effect:")
print(effect.to_string(index=False))