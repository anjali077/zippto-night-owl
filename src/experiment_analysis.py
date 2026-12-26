import pandas as pd
import numpy as np
from scipy import stats

df = pd.read_csv(
    "data/processed/orders_with_economics.csv"
)

assignment = pd.read_csv(
    "data/raw/experiment_assignment.csv"
)

customers = pd.read_csv(
    "data/raw/customers.csv"
)

print("Total assigned users:", len(assignment))

assert assignment["customer_id"].is_unique

# CHECKING RANDOMIZATION
group_counts = assignment[
    "experiment_group"
].value_counts()

print("\nExperiment group distribution:")
print(group_counts)

# SAMPLE RATIO MISMATCH SRM TEST
expected = len(assignment) / 2

chi_square, p_value = stats.chisquare(
    group_counts.values,
    f_exp=[expected, expected]
)

print("\nSample Ratio Mismatch Test:")
print("Chi-square statistic:", chi_square)
print("P-value:", p_value)

if p_value < 0.05:
    print("Warning: Significant allocation imbalance")
else:
    print("No significant allocation imbalance detected")

# CHECK CITY WISE BALANCE
customer_groups = assignment.merge(
    customers,
    on="customer_id",
    how="left",
    validate="one_to_one"
)

city_balance = pd.crosstab(
    customer_groups["city"],
    customer_groups["experiment_group"]
)

print("\nCity-wise experiment balance:")
print(city_balance)

chi2, city_p_value, dof, expected = (
    stats.chi2_contingency(city_balance)
)

print("\nCity balance p-value:", city_p_value)

# BUILD THE USER LEVEL EXPERIMENT
night_orders = df[
    (df["since_launch"] == True) &
    (df["hour_band"] == "Night")
].copy()

# ORDER OF CUSTOMER LEVEL
user_metrics = night_orders.groupby(
    "customer_id"
).agg(
    night_orders=("order_id", "count"),
    total_gmv=("gmv", "sum"),
    total_margin=("contribution_margin", "sum"),
    variable_margin=("variable_margin", "sum")
).reset_index()

# MERGE WITH ASSIGNED CUSTOMERS
experiment = assignment.merge(
    user_metrics,
    on="customer_id",
    how="left",
    validate="one_to_one"
)

columns = [
    "night_orders",
    "total_gmv",
    "total_margin",
    "variable_margin"
]

experiment[columns] = experiment[columns].fillna(0)

experiment["converted"] = (
    experiment["night_orders"] > 0
).astype(int)

assert len(experiment) == 42000

# CALCULATING EXPERIMENT METRICS
summary = experiment.groupby(
    "experiment_group"
).agg(
    assigned_users=("customer_id", "count"),
    converted_users=("converted", "sum"),
    night_orders=("night_orders", "sum"),
    total_gmv=("total_gmv", "sum"),
    total_margin=("total_margin", "sum")
)

summary["conversion_rate"] = (
    summary["converted_users"] /
    summary["assigned_users"] * 100
)

summary["orders_per_user"] = (
    summary["night_orders"] /
    summary["assigned_users"]
)

summary["aov"] = (
    summary["total_gmv"] /
    summary["night_orders"]
)

summary["margin_per_order"] = (
    summary["total_margin"] /
    summary["night_orders"]
)

summary["margin_per_user"] = (
    summary["total_margin"] /
    summary["assigned_users"]
)

print("\nExperiment Results:")
print(summary.T)

# RESULT
summary.to_csv(
    "reports/experiment_summary.csv"
)

print("\nExperiment summary saved successfully!")

# CHECKING PRE-LUNCH CUSTOMER BEHAVIOUR
pre_launch = df[df["since_launch"] == False]

pre_counts = pre_launch.groupby(
    "customer_id"
).size().reset_index(name="pre_launch_orders")

baseline = assignment.merge(
    pre_counts,
    on="customer_id",
    how="left"
)

baseline["pre_launch_orders"] = (
    baseline["pre_launch_orders"].fillna(0)
)

print("\nPre-launch behavioral balance:")

print(
    baseline.groupby("experiment_group")[
        "pre_launch_orders"
    ].mean()
)

treatment_pre = baseline[
    baseline["experiment_group"] == "free_delivery"
]["pre_launch_orders"]

control_pre = baseline[
    baseline["experiment_group"] == "control"
]["pre_launch_orders"]

test = stats.ttest_ind(
    treatment_pre,
    control_pre,
    equal_var=False
)

print("Pre-launch balance p-value:", test.pvalue)

# HYPOTHESIS TESTING 
treatment = experiment[
    experiment["experiment_group"] == "free_delivery"
]

control = experiment[
    experiment["experiment_group"] == "control"
]

t_stat, p_value = stats.ttest_ind(
    treatment["night_orders"],
    control["night_orders"],
    equal_var=False
)

print("\nFrequency Hypothesis Test:")
print("T-statistic:", t_stat)
print("P-value:", p_value)

if p_value < 0.05:
    print("Statistically significant difference")
else:
    print("No statistically significant difference detected")

# CALCULATING 95% INTERVALS
def compare_means(treatment_values, control_values):

    t = np.asarray(treatment_values, dtype=float)
    c = np.asarray(control_values, dtype=float)

    difference = t.mean() - c.mean()

    vt = t.var(ddof=1) / len(t)
    vc = c.var(ddof=1) / len(c)

    standard_error = np.sqrt(vt + vc)

    degrees_freedom = (vt + vc)**2 / (
        vt**2 / (len(t) - 1) +
        vc**2 / (len(c) - 1)
    )

    critical_value = stats.t.ppf(
        0.975, degrees_freedom
    )

    lower = difference - critical_value * standard_error
    upper = difference + critical_value * standard_error

    test = stats.ttest_ind(t, c, equal_var=False)

    return {
        "control": c.mean(),
        "treatment": t.mean(),
        "difference": difference,
        "ci_lower": lower,
        "ci_upper": upper,
        "p_value": test.pvalue
    }

# TEST CONVERSION, FREQUENCY AND MARGIN
results = []

metrics = {
    "Conversion rate": "converted",
    "Orders per assigned user": "night_orders",
    "Contribution margin per user": "total_margin",
    "Variable margin per user": "variable_margin"
}

for name, column in metrics.items():

    result = compare_means(
        treatment[column],
        control[column]
    )

    result["metric"] = name

    results.append(result)

statistical_results = pd.DataFrame(results)

print("\nStatistical Results:")
print(statistical_results.to_string(index=False))

# TEST AOV AND MARGIN PER ORDER
def ratio_test(numerator, denominator):

    def calculate(group):

        x = group[numerator].to_numpy()
        y = group[denominator].to_numpy()

        ratio = x.sum() / y.sum()

        variance = np.var(
            x - ratio * y,
            ddof=1
        ) / (len(x) * y.mean()**2)

        return ratio, variance

    t_ratio, t_var = calculate(treatment)
    c_ratio, c_var = calculate(control)

    difference = t_ratio - c_ratio

    se = np.sqrt(t_var + c_var)

    z = difference / se

    return {
        "control": c_ratio,
        "treatment": t_ratio,
        "difference": difference,
        "ci_lower": difference - 1.96 * se,
        "ci_upper": difference + 1.96 * se,
        "p_value": 2 * stats.norm.sf(abs(z))
    }


for name, numerator in [
    ("Average order value", "total_gmv"),
    ("Contribution margin per order", "total_margin")
]:

    result = ratio_test(numerator, "night_orders")

    result["metric"] = name

    results.append(result)

statistical_results = pd.DataFrame(results)

statistical_results.to_csv(
    "reports/experiment_statistical_tests.csv",
    index=False
)

print("\nFinal Statistical Results:")
print(statistical_results.to_string(index=False))

# CHECK THE WEEKLY NOVELTY EFFECT
weekly = night_orders.merge(
    assignment[["customer_id", "experiment_group"]],
    on="customer_id",
    how="left"
)

weekly_summary = weekly.groupby(
    ["study_week", "experiment_group"]
).size().unstack(fill_value=0)

weekly_summary = weekly_summary.reindex(
    range(9, 17),
    fill_value=0
)

weekly_summary["control_frequency"] = (
    weekly_summary["control"] /
    len(control)
)

weekly_summary["treatment_frequency"] = (
    weekly_summary["free_delivery"] /
    len(treatment)
)

weekly_summary["lift_percentage"] = (
    weekly_summary["treatment_frequency"] /
    weekly_summary["control_frequency"] - 1
) * 100

print("\nWeekly Experiment Performance:")
print(weekly_summary)

weekly_summary.to_csv(
    "reports/weekly_experiment.csv"
)

# CREATING WEEKLY LIFT CHART
import matplotlib.pyplot as plt

plt.figure(figsize=(10, 5))

plt.plot(
    weekly_summary.index,
    weekly_summary["lift_percentage"],
    marker="o",
    color="purple"
)

plt.axhline(0, color="black", linestyle="--")

plt.title("Weekly Free Delivery Experiment Lift")
plt.xlabel("Study Week")
plt.ylabel("Frequency Lift (%)")
plt.xticks(range(9, 17))
plt.grid(alpha=0.3)
plt.tight_layout()

plt.savefig(
    "reports/weekly_experiment_lift.png",
    dpi=300
)

plt.close()

# TESTING NOVELTY STATISTICALLY
early = weekly[
    weekly["study_week"].between(9, 12)
].groupby("customer_id").size()

late = weekly[
    weekly["study_week"].between(13, 16)
].groupby("customer_id").size()

experiment["early_frequency"] = (
    experiment["customer_id"].map(early).fillna(0) / 4
)

experiment["late_frequency"] = (
    experiment["customer_id"].map(late).fillna(0) / 4
)

experiment["frequency_change"] = (
    experiment["late_frequency"] -
    experiment["early_frequency"]
)

novelty_result = compare_means(
    experiment.loc[
        experiment["experiment_group"] == "free_delivery",
        "frequency_change"
    ],
    experiment.loc[
        experiment["experiment_group"] == "control",
        "frequency_change"
    ]
)

print("\nNovelty Effect Test:")
print(novelty_result)

pd.DataFrame([novelty_result]).to_csv(
    "reports/novelty_test.csv",
    index=False
)
