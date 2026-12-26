import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

df = pd.read_csv(
    "data/processed/orders_with_economics.csv"
)

df["order_date"] = pd.to_datetime(df["order_date"])

night = df[
    (df["since_launch"] == True) &
    (df["hour_band"] == "Night")
]

daily = night.groupby("order_date").size()

daily = daily.reindex(
    pd.date_range("2026-09-28", "2026-11-22"),
    fill_value=0
)

# Reserve the last 14 days for testing
train = daily.iloc[:-14]
test = daily.iloc[-14:]


def seasonal_naive(history, periods):

    return np.resize(
        history.iloc[-7:].values,
        periods
    )


def weekday_average(history, dates):

    recent = history.iloc[-28:]

    averages = recent.groupby(
        recent.index.dayofweek
    ).mean()

    return np.array([
        averages[date.dayofweek]
        for date in dates
    ])


pred1 = seasonal_naive(train, len(test))

pred2 = weekday_average(train, test.index)

mae1 = np.mean(np.abs(test.values - pred1))
mae2 = np.mean(np.abs(test.values - pred2))

print("Seasonal Naive MAE:", mae1)
print("Weekday Average MAE:", mae2)

future_dates = pd.date_range(
    start=daily.index[-1] + pd.Timedelta(days=1),
    periods=28
)

if mae1 <= mae2:

    model = "Seasonal Naive"

    predictions = seasonal_naive(daily, 28)

else:

    model = "Weekday Average"

    predictions = weekday_average(
        daily, future_dates
    )

forecast = pd.DataFrame({
    "date": future_dates,
    "forecast_orders": np.round(predictions).astype(int)
})

forecast["forecast_week"] = (
    np.arange(28) // 7 + 1
)

weekly_forecast = forecast.groupby(
    "forecast_week"
)["forecast_orders"].sum().reset_index()

print("\nSelected forecasting model:", model)

print("\nFour-week demand forecast:")
print(weekly_forecast)

forecast.to_csv(
    "reports/night_demand_forecast.csv",
    index=False
)

weekly_forecast.to_csv(
    "reports/weekly_demand_forecast.csv",
    index=False
)

pd.DataFrame({
    "model": ["Seasonal Naive", "Weekday Average"],
    "validation_mae": [mae1, mae2]
}).to_csv(
    "reports/forecast_model_evaluation.csv",
    index=False
)

plt.figure(figsize=(12, 5))

plt.plot(
    daily.index,
    daily.values,
    label="Historical Demand",
    color="blue"
)

plt.plot(
    forecast["date"],
    forecast["forecast_orders"],
    label="Forecast",
    color="orange",
    linestyle="--"
)

plt.axvline(
    daily.index[-1],
    color="black",
    linestyle=":"
)

plt.title("Zippto Night Demand - 4 Week Forecast")
plt.xlabel("Date")
plt.ylabel("Night Orders")
plt.legend()
plt.tight_layout()

plt.savefig(
    "reports/demand_forecast.png",
    dpi=300
)

plt.close()

print("\nForecast generated successfully!")