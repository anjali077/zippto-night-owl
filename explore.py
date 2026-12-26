import pandas as pd

orders = pd.read_csv("data/raw/orders.csv")

print("Dataset Shape:")
print(orders.shape)

print("\nFirst 5 Rows:")
print(orders.head())

print("\nColumn Names:")
print(orders.columns)

print("\nData Types:")
print(orders.dtypes)

print("\nMissing Values:")
print(orders.isnull().sum())

print("\nDuplicate Rows:")
print(orders.duplicated().sum())