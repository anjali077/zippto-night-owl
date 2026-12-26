import duckdb
import pandas as pd
import re

con = duckdb.connect("data/processed/zippto.duckdb")

files = {
    "orders": "data/processed/orders_with_economics.csv",
    "raw_orders": "data/raw/orders.csv",
    "experiment_assignment": "data/raw/experiment_assignment.csv",
    "store_nights": "reports/store_night_costs.csv"
}

for table, path in files.items():
    con.execute(f"""
        CREATE OR REPLACE TABLE {table} AS
        SELECT * FROM read_csv_auto('{path}')
    """)

print("Database created successfully!")
print(con.execute("SHOW TABLES").df())

with open(
    "sql/business_questions.sql",
    "r",
    encoding="utf-8"
) as file:
    sql_content = file.read()

queries = re.findall(
    r"-- Q(\d+)\s*(.*?)(?=-- Q\d+|\Z)",
    sql_content,
    re.DOTALL
)

print("\nTotal queries found:", len(queries))

assert len(queries) == 12, "Expected 12 SQL queries"

answers = []

for question_number, query in queries:

    result = con.execute(query.strip()).df()

    print(f"\nQuestion {question_number}")
    print(result.to_string(index=False))

    answers.append({
        "question": question_number,
        "answer": result.to_json(orient="records"),
        "sql_query": query.strip()
    })

pd.DataFrame(answers).to_csv(
    "reports/answer_table.csv",
    index=False
)

con.close()

print("\nAnswer table saved successfully!")