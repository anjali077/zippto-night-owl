import pandas as pd
import json
from pathlib import Path
from html import escape

REPORTS = Path("reports")

audit = pd.read_csv(REPORTS / "data_quality_report.csv")
answers = pd.read_csv(REPORTS / "answer_table.csv")
experiment = pd.read_csv(REPORTS / "experiment_summary.csv")
statistical = pd.read_csv(REPORTS / "experiment_statistical_tests.csv")
weekly = pd.read_csv(REPORTS / "weekly_experiment.csv")
novelty = pd.read_csv(REPORTS / "novelty_test.csv")

orders = pd.read_csv(
    "data/processed/orders_with_economics.csv"
)

post = orders[orders["since_launch"] == True]

city_margin = post.groupby(
    ["city", "hour_band"]
).agg(
    orders=("order_id", "count"),
    net_revenue=("net_revenue", "sum"),
    rider_cost=("rider_cost_per_order", "sum"),
    packaging_cost=("packaging_cost", "sum"),
    store_cost=("store_cost_per_order", "sum"),
    margin_per_order=("contribution_margin", "mean")
).reset_index()

hourly = post.groupby("order_hour").agg(
    orders=("order_id", "count"),
    margin_per_order=("contribution_margin", "mean")
).reset_index()


def table(data):
    return data.round(4).to_html(index=False)


report = """
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<title>Zippto Night Owl - Project Report</title>

<style>
body {
    font-family: Arial, sans-serif;
    color: #172033;
    max-width: 1000px;
    margin: 40px auto;
    line-height: 1.6;
}

h1 { color: #312e81; }
h2 {
    color: #4338ca;
    border-bottom: 2px solid #ddd;
    padding-bottom: 8px;
}

table {
    border-collapse: collapse;
    width: 100%;
    font-size: 11px;
    margin: 20px 0;
}

th, td {
    border: 1px solid #ddd;
    padding: 8px;
    text-align: left;
}

th {
    background: #312e81;
    color: white;
}

pre {
    background: #f1f5f9;
    padding: 14px;
    white-space: pre-wrap;
    font-size: 11px;
}

.cover {
    text-align: center;
    padding: 100px 20px;
}

.page-break {
    page-break-before: always;
}

img { max-width: 100%; }

@page {
    size: A4 landscape;
    margin: 12mm;
}

@media print {
    body { margin: 0; max-width: none; }
    tr { break-inside: avoid; }
    h2, h3 { break-after: avoid; }
}

table {
    table-layout: fixed;
    font-size: 10px;
}

th, td {
    overflow-wrap: anywhere;
}

</style>
</head>

<body>

<div class="cover">
<h1>ZIP PTO NIGHT OWL</h1>
<h2>Are Late-Night Orders Making or Losing Money?</h2>

<p>Data Analyst (Gen AI) — Round 2</p>
<p><strong>Prepared by: Anjali Singh</strong></p>

<p>Python | DuckDB | SQL | Streamlit</p>

<p>December 2026</p>
</div>

<div class="page-break"></div>

<h2>1. CFO Decision Memo</h2>

<p><strong>Recommendation:</strong>
Continue night delivery as a controlled pilot rather than
expanding it across all cities.</p>

<h3>Three Key Findings</h3>

<ol>
<li>
Night orders lose ₹21.52 per order, compared with a
positive contribution of ₹97.17 for daytime orders.
</li>

<li>
Hyderabad has the most negative night contribution margin
at ₹52.14 loss per order. Bengaluru is closest to break-even.
</li>

<li>
Night repeat rate is 85.72%. Free delivery generated
14.86% more night orders per assigned customer.
</li>
</ol>

<h3>Recommended Actions</h3>

<ul>
<li>Optimize rider and night store operating costs.</li>
<li>Review profitability at individual store level.</li>
<li>Evaluate targeted incentives and minimum basket values.</li>
<li>Continue controlled testing before expanding free delivery.</li>
</ul>

<h3>Risks and Limitations</h3>

<p>
The observation period covers eight post-launch weeks.
Repeat ordering does not establish long-term habit formation.
Contribution margin is not total corporate profit.
Experimental decisions should consider margin per assigned
user and confidence intervals.
</p>

<div class="page-break"></div>

<h2>2. Project Overview</h2>

<p>
The objective is to evaluate the profitability, customer
behavior and experimental impact of Zippto's night
delivery service across four Indian cities.
</p>

<p>
Night orders are defined as orders placed between
00:00 and 04:00 IST. The launch date is 28 September 2026.
</p>

<h2>3. Dataset and Data Quality</h2>

<p>Original records: 340,249</p>
<p>Cleaned delivered orders: 316,981</p>
<p>Customers: 42,000</p>
<p>Stores: 28</p>
<p>Night-enabled stores: 16</p>
<p>Riders: 240</p>

"""

report += table(audit)

report += """
<h3>Row Reconciliation</h3>

<ul>
<li>Raw rows: 340,249</li>
<li>After exact deduplication: 339,116</li>
<li>After normalized deduplication: 336,547</li>
<li>After excluding tests: 335,647</li>
<li>After excluding cancelled orders: 326,986</li>
<li>After refund reconciliation: 316,981 delivered orders</li>
</ul>

<p>
Refund transactions were matched with their original
orders to calculate net GMV. All timestamps were
standardized to IST before determining hour bands.
</p>

<h2>4. Unit Economics</h2>

<p>
Net Revenue = 22% × (GMV − Discount) + Delivery Fee
</p>

<p>
Contribution Margin = Net Revenue − Rider Cost
− Packaging Cost − Allocated Store Cost
</p>

<p>
Total fixed night store cost:
16 stores × 56 nights × ₹2,300 = ₹20,60,800.
</p>

<p>
A complete store-night calendar ensures that costs
from nights without orders are included.
The actual dataset has zero empty store-nights.
</p>

<h3>City-wise Profitability</h3>
"""

report += table(city_margin)

report += "<h3>Hourly Profitability</h3>"
report += table(hourly)

report += """
<p>
The primary contribution-margin definition follows the
supplied cost sheet. Refunds reduce net GMV but are not
explicitly deducted in the provided net-revenue formula.
</p>

<div class="page-break"></div>
<h2>5. Answers to the 12 Business Questions</h2>
"""

questions = [
    "Total cleaned delivered orders",
    "Net GMV by city ranked",
    "Percentage of night orders",
    "Average order value",
    "On-time delivery percentage",
    "Contribution margin per order",
    "Most loss-making night city",
    "Night repeat rate",
    "Refund rate",
    "Duplicate rows removed",
    "Raw UTC timestamps",
    "Experiment frequency and lift"
]

for i, row in enumerate(answers.itertuples(index=False)):

    report += f"<h3>Q{i + 1}. {questions[i]}</h3>"

    result = pd.DataFrame(json.loads(row.answer))

    report += table(result)

    report += "<h4>SQL Query</h4>"

    report += f"<pre>{escape(row.sql_query)}</pre>"

report += """
<div class="page-break"></div>

<h2>6. A/B Experiment Analysis</h2>

<p>
The experiment compares free delivery with control.
All assigned customers are included, even those
who placed zero night orders.
</p>

<h3>Experiment Summary</h3>
"""

report += table(experiment)

report += "<h3>Statistical Tests and Confidence Intervals</h3>"

report += table(statistical)

report += """
<p>
Welch's t-test evaluates differences in user-level
means. Ratio metrics use the user-level delta method.
Statistical significance is assessed at p &lt; 0.05.
A confidence interval excluding zero indicates evidence
of a difference under the corresponding test.
</p>

<h3>Weekly Novelty Effect</h3>
"""

report += table(weekly)

if (REPORTS / "weekly_experiment_lift.png").exists():
    report += '<img src="weekly_experiment_lift.png">'

report += "<h3>Novelty Effect Test</h3>"

report += table(novelty)

report += """
<h2>7. Interactive Dashboard</h2>

<p>
The Streamlit dashboard provides interactive city,
hour-band, week and experiment-group filters.
It includes order volume, GMV, AOV, repeat rate,
on-time delivery, contribution margin and store-level
drill-down.
</p>

<h2>8. AI Judgment</h2>

<h3>Where AI Helped</h3>

<p>
AI assisted with data cleaning, SQL development,
statistical methods, dashboard development and debugging.
</p>

<h3>Where AI Guidance Was Wrong</h3>

<p>
An initial exact-duplicate check identified only 1,133
duplicate rows. Further normalization identified 2,569
additional duplicates. The final count was 3,702.
</p>

<p>
AI also initially marked the unit economics stage
complete before confirming that its output file existed.
The missing file was discovered during SQL execution
and corrected.
</p>

<h3>Verification</h3>

<p>
Cleaning row counts, unique order identifiers, refund
relationships, store cost reconciliation and SQL outputs
were checked through the reproducible analysis pipeline.
</p>

<h2>9. Conclusion</h2>

<p>
Night delivery demonstrates promising demand but
negative contribution margin. A city-specific strategy,
targeted incentives and continued experimental evaluation
are recommended before expansion.
</p>

</body>
</html>
"""
bonus = """
<h2>10. Bonus Analytics</h2>

<h3>Daytime Spillover Analysis</h3>
"""

bonus += table(
    pd.read_csv(REPORTS / "daytime_spillover.csv")
)

bonus += """
<p>
The comparison between night and non-night customers
is observational and does not establish causation.
</p>

<h3>Randomized Offer Effect on Daytime Demand</h3>
"""

bonus += table(
    pd.read_csv(REPORTS / "daytime_experiment_effect.csv")
)

bonus += "<h3>Four-Week Demand Forecast</h3>"

bonus += table(
    pd.read_csv(REPORTS / "weekly_demand_forecast.csv")
)

bonus += "<h3>Forecast Model Evaluation</h3>"

bonus += table(
    pd.read_csv(REPORTS / "forecast_model_evaluation.csv")
)

bonus += """
<img src="demand_forecast.png">

<p>
Forecasting models were evaluated on the final 14 days
of historical observations using mean absolute error.
</p>

<h3>Ask the Data Assistant</h3>

<p>
A rule-based natural-language analytics assistant
calculates answers using actual filtered data.
It does not rely on fabricated AI-generated numbers.
</p>

<h2>11. Project Links</h2>

<p>
Repository:
<a href="https://github.com/anjali077/zippto-night-owl">
GitHub Repository
</a>
</p>

<p>
Live Dashboard:
<a href="https://zippto-night-owl-anjali.streamlit.app/">
Zippto Night Owl Analytics
</a>
</p>
"""

report = report.replace(
    "</body>",
    bonus + "</body>"
)

report = report.replace(
    "ZIP PTO NIGHT OWL",
    "ZIP PTO".replace(" ", "") + " NIGHT OWL"
)

output = REPORTS / "project_report.html"

output.write_text(report, encoding="utf-8")

print("Project report generated successfully!")
print(output.resolve())