# Code explanation — Public Data Pipeline Change Detection

This project is divided into small modules so that each file has one responsibility.
The coding style follows the practical patterns: Pandas DataFrames, Requests, SQL,
PostgreSQL connectivity, groupby/aggregation and Matplotlib/Seaborn charts.

## 1. `database/connection.py`

- `load_dotenv()` reads the database URL from `.env`.
- `os.getenv("DATABASE_URL")` reads the Neon connection string.
- `normalize_database_url()` makes SQLAlchemy use `psycopg2`, installed by `psycopg2-binary`.
- `create_engine()` creates the SQLAlchemy connection engine.
- `sslmode=require` enables SSL for Neon.
- `pool_pre_ping=True` checks connections before reusing them.
- `test_connection()` runs a small SQL query to verify the database connection.

## 2. `database/schema.py`

- `create_tables()` defines the PostgreSQL tables.
- `pipeline_runs` stores one row per pipeline execution.
- `schema_snapshots` stores the latest observed schema and distribution for each source.
- `change_reports` stores detected changes in JSONB format.
- `candidate_records` stores accepted-by-validation records waiting for approval.
- `curated_records` stores records after explicit approval.
- `quarantined_records` stores rejected rows and their reasons.
- `engine.begin()` manages a database transaction.

## 3. `database/repository.py`

- `get_latest_snapshot()` gets the previous baseline for one source.
- `save_pipeline_result()` stores the run, snapshot, changes, candidates and quarantined rows.
- `get_run_history()` reads all executions into a Pandas DataFrame.
- `get_run_changes()` retrieves the change report for a run.
- `get_run_records()` retrieves candidate, curated or quarantined rows.
- `approve_candidate_run()` copies candidate records into curated storage only after user approval.

## 4. `analytics/data_ingestion.py`

- `fetch_api_data()` uses `requests.get()` to download JSON from an API.
- `raise_for_status()` detects unsuccessful HTTP responses.
- `response.json()` converts JSON into Python objects.
- `read_uploaded_file()` reads CSV with `pd.read_csv()` and JSON with `json.load()`.
- `create_demo_data()` creates sample records to demonstrate added/removed fields, type changes and duplicates.

## 5. `analytics/data_cleaning.py`

- `clean_column_names()` standardises column names.
- `get_column_type()` identifies a simple type label for each Pandas Series.
- `get_schema()` returns a dictionary containing each column name and type.
- `clean_records()` converts incoming records into a DataFrame and applies standard column names.

## 6. `analytics/schema_detection.py`

- `compare_schemas()` compares old and new schema dictionaries.
- Set difference finds added and removed columns.
- Common columns are checked for data-type changes.
- The function returns a list of change reports.

## 7. `analytics/change_analysis.py`

- `build_distribution()` calculates numeric summary statistics or category percentages.
- `compare_distributions()` compares old and new summaries.
- A category percentage-point shift of 20 or more is reported.
- A numeric mean change of 30% or more is reported.
- `calculate_volume_change()` calculates the percentage difference in row counts.

## 8. `analytics/quarantine.py`

- `value_matches_type()` checks one value against the previous schema type.
- `split_records()` checks each row.
- Duplicate rows are quarantined.
- Values incompatible with the previous type are quarantined.
- Other rows become candidate records for review.

## 9. `analytics/pipeline.py`

- `run_pipeline()` coordinates all analytics modules.
- It creates the current DataFrame.
- It identifies the current schema and distribution.
- It loads the previous snapshot.
- It compares schema, distributions and row volume.
- It separates candidate and quarantined rows.
- It marks the run for review when configured changes are detected.
- It returns a result dictionary for database storage and dashboard display.

## 10. `visualizations/charts.py`

- `record_volume_chart()` plots row counts across pipeline runs.
- `numeric_distribution_chart()` plots a histogram for a selected numeric field.
- Both functions return Matplotlib figures for Streamlit to display.

## 11. `app.py`

- `st.set_page_config()` configures the dashboard.
- `test_connection()` and `create_tables()` verify PostgreSQL and prepare the schema.
- `st.sidebar.radio()` creates navigation.
- Overview displays KPI metrics and record-volume history.
- Run Pipeline allows demo, API and uploaded-file sources.
- The app loads the previous source snapshot and calls `run_pipeline()`.
- The database repository saves the results.
- Schema Changes displays column-level changes.
- Distribution Analysis displays statistical shifts and charts.
- Quarantine displays rejected rows.
- Approval and Curated Data requires explicit confirmation before copying candidates to curated storage.
- Run History displays previous executions.

## 12. Viva concepts

- **ETL:** Extract data, transform/validate it, and load approved data.
- **Schema:** Dataset columns and their data types.
- **Schema drift:** Change in columns or data types between runs.
- **Distribution shift:** Change in category percentages or numeric statistics.
- **Quarantine:** Separate records that fail configured validation.
- **Baseline:** Previous snapshot used for comparison.
- **Candidate data:** Validated data waiting for review and approval.
- **Curated data:** Data approved for use downstream.
- **JSONB:** PostgreSQL data type for storing JSON documents.
- **SQLAlchemy:** Python library that provides database engine and SQL execution support.

## 13. Limitations to explain honestly

This educational project uses inferred data types and fixed thresholds. It does not provide
a complete production-grade schema contract. New columns are reported but may be included
in candidate records. Removed columns are reported; they do not automatically quarantine
every record. The first run creates the baseline and cannot be compared with a previous run.
