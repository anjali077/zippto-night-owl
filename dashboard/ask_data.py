import re


def ask_data(question, df):

    q = question.lower().strip()

    data = df.copy()

    # Identify city
    for city in df["city"].unique():

        if city.lower() in q:
            data = data[data["city"] == city]
            break

    # Identify hour band
    if "night" in q and not re.search(r"\bday\b", q):
        data = data[data["hour_band"] == "Night"]

    elif re.search(r"\bday\b", q) and "night" not in q:
        data = data[data["hour_band"] == "Day"]

    if data.empty:
        return "No orders match this question and the current filters."

    # City profitability ranking
    if "city" in q and any(
        word in q for word in ["worst", "loss", "best", "profitable"]
    ):

        margins = data.groupby(
            "city"
        )["contribution_margin"].mean()

        if "best" in q or "most profitable" in q:
            city = margins.idxmax()
        else:
            city = margins.idxmin()

        return (
            f"{city} has a contribution margin "
            f"of ₹{margins[city]:,.2f} per order."
        )

    # Refund rate
    elif "refund" in q:

        rate = (
            data["refund_amount"].sum() /
            data["gmv"].sum()
        ) * 100

        return f"The refund rate is {rate:.2f}%."

    # Average order value
    elif "aov" in q or "average order value" in q:

        aov = data["gmv"].mean()

        return f"The average order value is ₹{aov:,.2f}."

    # Net GMV
    elif "net gmv" in q:

        value = data["net_gmv"].sum()

        return f"The net GMV is ₹{value:,.2f}."

    # Gross GMV
    elif "gmv" in q:

        value = data["gmv"].sum()

        return f"The gross GMV is ₹{value:,.2f}."

    # Contribution margin
    elif "margin" in q or "profit" in q or "loss" in q:

        margin = data["contribution_margin"].mean()

        total = data["contribution_margin"].sum()

        return (
            f"Contribution margin per order: ₹{margin:,.2f}\n\n"
            f"Total contribution margin: ₹{total:,.2f}"
        )

    # Repeat rate
    elif "repeat" in q:

        counts = data.groupby("customer_id").size()

        rate = (counts >= 2).mean() * 100

        return f"The repeat customer rate is {rate:.2f}%."

    # On-time delivery
    elif "on-time" in q or "on time" in q:

        rate = data["on_time"].mean() * 100

        return f"The on-time delivery rate is {rate:.2f}%."

    # Total orders
    elif "order" in q:

        return f"Total delivered orders: {len(data):,}."

    # Total customers
    elif "customer" in q:

        count = data["customer_id"].nunique()

        return f"Unique ordering customers: {count:,}."

    return (
        "I can answer questions about orders, GMV, AOV, "
        "contribution margin, refunds, repeat customers, "
        "on-time delivery and city profitability."
    )