import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]

st.set_page_config(
    page_title="Zippto Night Owl Analytics",
    page_icon="🌙",
    layout="wide"
)

@st.cache_data
def load_data():

    orders = pd.read_csv(
        BASE / "data/processed/orders_with_economics.csv"
    )

    assignment = pd.read_csv(
        BASE / "data/raw/experiment_assignment.csv"
    )

    if "experiment_group" not in orders.columns:

        orders = orders.merge(
            assignment[["customer_id", "experiment_group"]],
            on="customer_id",
            how="left",
            validate="many_to_one"
        )

    return orders[orders["since_launch"] == True].copy()

import subprocess
import sys
import os
from urllib.request import urlretrieve
from zipfile import ZipFile

if not (
    BASE / "data/processed/orders_with_economics.csv"
).exists():

    with st.spinner("Preparing Zippto analytics dataset..."):

        raw = BASE / "data/raw"
        raw.mkdir(parents=True, exist_ok=True)

        (BASE / "data/processed").mkdir(
            parents=True, exist_ok=True
        )

        (BASE / "reports").mkdir(exist_ok=True)

        url = (
            "https://d2ufls9ug2ki79.cloudfront.net/"
            "uploaded/1797833337810-zippto_night_owl_v1.1.zip"
        )

        archive = raw / "dataset.zip"

        urlretrieve(url, archive)

        with ZipFile(archive) as zip_file:
            zip_file.extractall(raw)

        for script in [
            "cleaning.py",
            "unit_economics.py",
            "sql_analysis.py",
            "experiment_analysis.py"
        ]:

            subprocess.run(
                [sys.executable, str(BASE / "src" / script)],
                cwd=BASE,
                env={**os.environ, "MPLBACKEND": "Agg"},
                check=True
            )

df = load_data()

st.title("🌙 Zippto Night Owl")

st.caption(
    "Delivery Profitability & Growth Intelligence | "
    "28 September – 22 November 2026"
)

# INTERACTIVE FILTERS
st.sidebar.header("Dashboard Filters")

cities = st.sidebar.multiselect(
    "City",
    sorted(df["city"].unique()),
    default=sorted(df["city"].unique())
)

hour_bands = st.sidebar.multiselect(
    "Hour Band",
    ["Day", "Night"],
    default=["Day", "Night"]
)

weeks = st.sidebar.multiselect(
    "Study Week",
    sorted(df["study_week"].unique()),
    default=sorted(df["study_week"].unique())
)

groups = st.sidebar.multiselect(
    "Experiment Group",
    ["control", "free_delivery"],
    default=["control", "free_delivery"]
)

filtered = df[
    df["city"].isin(cities) &
    df["hour_band"].isin(hour_bands) &
    df["study_week"].isin(weeks) &
    df["experiment_group"].isin(groups)
].copy()

if filtered.empty:
    st.warning("No orders match your selected filters.")
    st.stop()

# KPI METRICS
total_orders = len(filtered)

total_gmv = filtered["gmv"].sum()

net_gmv = filtered["net_gmv"].sum()

aov = filtered["gmv"].mean()

margin_per_order = filtered[
    "contribution_margin"
].mean()

on_time_rate = filtered["on_time"].mean() * 100

customer_counts = filtered.groupby(
    "customer_id"
).size()

repeat_rate = (
    (customer_counts >= 2).mean() * 100
)

col1, col2, col3 = st.columns(3)

col1.metric("Delivered Orders", f"{total_orders:,}")
col2.metric("Gross GMV", f"₹{total_gmv:,.0f}")
col3.metric("Average Order Value", f"₹{aov:,.2f}")

col4, col5, col6 = st.columns(3)

col4.metric("Margin per Order", f"₹{margin_per_order:,.2f}")
col5.metric("Repeat Rate", f"{repeat_rate:.2f}%")
col6.metric("On-Time Delivery", f"{on_time_rate:.2f}%")

st.caption(
    "Repeat rate is the percentage of customers with "
    "at least two orders within the current filters."
)

st.caption(f"Net GMV after refunds: ₹{net_gmv:,.2f}")

st.divider()

# DASHBOARD NAVIGATION 
overview, economics, experiment_tab, quality, answers, bonus_tab = st.tabs([
    "Overview",
    "Unit Economics",
    "A/B Experiment",
    "Data Quality",
    "Business Answers", 
    "Bonus Insights"
])

# EXECUTIVE OVERVIEW CHARTS
with overview:

    st.subheader("Order Volume and Delivery Performance")

    left, right = st.columns(2)

    city_orders = filtered.groupby(
        ["city", "hour_band"]
    ).size().reset_index(name="orders")

    fig = px.bar(
        city_orders,
        x="city",
        y="orders",
        color="hour_band",
        barmode="group",
        title="Orders by City",
        color_discrete_map={
            "Day": "#F59E0B",
            "Night": "#6366F1"
        }
    )

    left.plotly_chart(fig, use_container_width=True)

    band_orders = filtered.groupby(
        "hour_band"
    ).size().reset_index(name="orders")

    fig = px.pie(
        band_orders,
        names="hour_band",
        values="orders",
        hole=0.55,
        title="Day vs Night Order Share",
        color="hour_band",
        color_discrete_map={
            "Day": "#F59E0B",
            "Night": "#6366F1"
        }
    )

    right.plotly_chart(fig, use_container_width=True)

    weekly_orders = filtered.groupby(
        ["study_week", "hour_band"]
    ).size().reset_index(name="orders")

    fig = px.line(
        weekly_orders,
        x="study_week",
        y="orders",
        color="hour_band",
        markers=True,
        title="Weekly Demand Trend"
    )

    st.plotly_chart(fig, use_container_width=True)
    
    # UNIT ECONOMICS
    
with economics:
    st.subheader("Contribution Margin Analysis")

    hourly = filtered.groupby(
        "order_hour"
    ).agg(
        margin_per_order=("contribution_margin", "mean")
    ).reset_index()

    hourly["status"] = hourly[
        "margin_per_order"
    ].apply(
        lambda x: "Profit" if x >= 0 else "Loss"
    )

    fig = px.bar(
        hourly,
        x="order_hour",
        y="margin_per_order",
        color="status",
        title="Contribution Margin by Hour (IST)",
        color_discrete_map={
            "Profit": "#16A34A",
            "Loss": "#DC2626"
        }
    )

    fig.add_hline(y=0)

    st.plotly_chart(fig, use_container_width=True)

    city_margin = filtered.groupby(
        ["city", "hour_band"]
    )["contribution_margin"].mean().reset_index()

    fig = px.bar(
        city_margin,
        x="city",
        y="contribution_margin",
        color="hour_band",
        barmode="group",
        title="Contribution Margin per Order by City"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Revenue-to-Margin Breakdown")

    breakdown = pd.DataFrame({
        "Component": [
            "Net Revenue",
            "Rider Cost",
            "Packaging Cost",
            "Night Store Cost",
            "Contribution Margin"
        ],
        "Amount (INR)": [
            filtered["net_revenue"].sum(),
            -filtered["rider_cost_per_order"].sum(),
            -filtered["packaging_cost"].sum(),
            -filtered["store_cost_per_order"].sum(),
            filtered["contribution_margin"].sum()
        ]
    })

    st.dataframe(
        breakdown,
        use_container_width=True,
        hide_index=True
    )

    st.subheader("Store-Level Drill-down")

    selected_city = st.selectbox(
        "Select a city for detailed analysis",
        sorted(filtered["city"].unique())
    )

    store_details = filtered[
        filtered["city"] == selected_city
    ].groupby("store_id").agg(
        orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        margin_per_order=("contribution_margin", "mean"),
        on_time_rate=("on_time", "mean")
    ).reset_index()

    store_details["on_time_rate"] *= 100

    st.dataframe(
        store_details.round(2),
        use_container_width=True,
        hide_index=True
    )

# A/B EXPERIMENT SECTION
with experiment_tab:

    st.subheader("Free Delivery vs Control")

    st.info(
        "Experiment results represent the full assigned "
        "population and are independent of sidebar filters."
    )

    experiment_file = BASE / "reports/experiment_summary.csv"

    if experiment_file.exists():

        exp = pd.read_csv(experiment_file)

        st.dataframe(
            exp.round(4),
            use_container_width=True,
            hide_index=True
        )

        fig = px.bar(
            exp,
            x="experiment_group",
            y="orders_per_user",
            color="experiment_group",
            title="Night Orders per Assigned User"
        )

        st.plotly_chart(fig, use_container_width=True)

    stats_file = (
        BASE / "reports/experiment_statistical_tests.csv"
    )

    if stats_file.exists():

        st.subheader("Statistical Significance and Confidence Intervals")

        statistical = pd.read_csv(stats_file)

        st.dataframe(
            statistical.round(6),
            use_container_width=True,
            hide_index=True
        )

    weekly_file = BASE / "reports/weekly_experiment.csv"

    if weekly_file.exists():

        weekly = pd.read_csv(weekly_file)

        fig = px.line(
            weekly,
            x="study_week",
            y="lift_percentage",
            markers=True,
            title="Weekly Treatment Lift — Novelty Effect"
        )

        fig.add_hline(y=0)

        st.plotly_chart(fig, use_container_width=True)

    novelty_file = BASE / "reports/novelty_test.csv"

    if novelty_file.exists():

        st.subheader("Novelty Effect Statistical Test")

        st.dataframe(
            pd.read_csv(novelty_file),
            use_container_width=True,
            hide_index=True
        ) 

# DATA QUALITY AND BUSINESS ANSWERS
with quality:

    st.subheader("Data Cleaning Audit")
    st.caption("Audit covers the complete original dataset.")

    quality_file = BASE / "reports/data_quality_report.csv"

    if quality_file.exists():

        audit = pd.read_csv(quality_file)

        st.dataframe(
            audit,
            use_container_width=True,
            hide_index=True
        )

    st.metric("Original Raw Records", "340,249")
    st.metric("Cleaned Delivered Orders", "316,981")
    st.metric("Duplicate Rows Removed", "3,702")


with answers:

    st.subheader("12 Business Questions")
    st.caption("Answers use the scope specified in each question.")

    answer_file = BASE / "reports/answer_table.csv"

    if answer_file.exists():

        answer_table = pd.read_csv(answer_file)

        for _, row in answer_table.iterrows():

            with st.expander(
                f"Business Question {row['question']}"
            ):

                st.write(row["answer"])

                st.code(
                    row["sql_query"],
                    language="sql"
                ) 


with bonus_tab:

    st.header("Advanced Analytics")

    st.subheader("Daytime Spillover Analysis")

    spillover_file = BASE / "reports/daytime_spillover.csv"

    if spillover_file.exists():

        spillover = pd.read_csv(spillover_file)

        st.dataframe(
            spillover.round(4),
            use_container_width=True,
            hide_index=True
        )

        fig = px.bar(
            spillover,
            x="customer_type",
            y=[
                "pre_launch_day_orders",
                "post_launch_day_orders"
            ],
            barmode="group",
            title="Daytime Orders per Customer"
        )

        st.plotly_chart(fig, use_container_width=True)

        st.caption(
            "This comparison is observational and does not "
            "establish that night ordering causes daytime demand."
        )

    effect_file = BASE / "reports/daytime_experiment_effect.csv"

    if effect_file.exists():

        st.subheader("Randomized Offer Effect on Daytime Demand")

        st.dataframe(
            pd.read_csv(effect_file),
            hide_index=True
        )

    st.divider()

    st.subheader("Four-Week Night Demand Forecast")

    forecast_file = BASE / "reports/night_demand_forecast.csv"

    if forecast_file.exists():

        forecast = pd.read_csv(forecast_file)

        fig = px.line(
            forecast,
            x="date",
            y="forecast_orders",
            markers=True,
            title="Forecasted Night Order Demand"
        )

        st.plotly_chart(fig, use_container_width=True)

        st.metric(
            "Predicted Orders — Next 28 Days",
            f"{forecast['forecast_orders'].sum():,}"
        )

        st.caption(
            "Forecast uses historical demand patterns "
            "and assumes reasonably stable conditions."
        )

    evaluation_file = BASE / "reports/forecast_model_evaluation.csv"

    if evaluation_file.exists():

        st.dataframe(
            pd.read_csv(evaluation_file),
            hide_index=True
        )

    st.divider()

    st.subheader("💬 Ask Zippto Data")

    st.caption(
        "Rule-based analytics assistant. Answers are calculated "
        "from the current dashboard filters."
    )

    from ask_data import ask_data

    question = st.text_input(
        "Ask a business question",
        placeholder="Which city has the worst night margin?"
    )

    if st.button("Ask Data") and question.strip():

        response = ask_data(question, filtered)

        with st.chat_message("user"):
            st.write(question)

        with st.chat_message("assistant"):
            st.write(response)                