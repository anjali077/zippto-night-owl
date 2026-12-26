# AI Judgment & Human Verification

## Where AI helped

AI assistance was used for:

- Understanding the dataset structure and planning the analysis.
- Developing data cleaning and SQL queries.
- Designing contribution-margin calculations.
- Understanding hypothesis testing and confidence intervals.
- Developing and debugging the Streamlit dashboard.

## How the results were checked

- Compared raw and cleaned row counts at each processing stage.
- Verified unique order identifiers after normalization.
- Confirmed that all refund records matched their original delivered orders.
- Reconciled total allocated store costs with the operating calendar.
- Compared Python calculations with DuckDB SQL results.
- Executed the scripts locally and checked the reported outputs.

## Where AI guidance was wrong

An initial duplicate check identified 1,133 exact duplicate rows. This was insufficient as a complete deduplication approach. Further normalization revealed another 2,569 equivalent records containing different city spellings or timezone representations. The final duplicate removal count was 3,702.

AI also marked the unit economics stage as complete before confirming that its output CSV had actually been generated. Running the SQL analysis exposed the missing file. The pipeline was corrected by explicitly saving the financial dataset before executing the SQL queries.

## Responsibility

AI was used as a development and learning assistant. The analysis must be reproducible from the original dataset, and all important assumptions, calculations and limitations must be understood and verified before submission.