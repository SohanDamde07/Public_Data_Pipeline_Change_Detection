# Public Data Pipeline Change Detection

A DEVL mini-project for detecting schema changes, record-volume changes and distribution shifts in recurring public datasets and API responses. It separates incompatible records, stores pipeline history in PostgreSQL, and provides a Streamlit dashboard.

The project is configured for **Neon PostgreSQL**, so a local PostgreSQL server is not required.

## Setup

1. Create a project on https://neon.com/.
2. In the Neon dashboard, click **Connect** and copy the connection string.
3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Copy `.env.example` to `.env` and paste your Neon connection string after `DATABASE_URL=`. Keep `sslmode=require`. Never share or upload `.env`.
5. Start the Streamlit app:

```bash
streamlit run app.py
```

The app tests the connection and creates the project's tables automatically.

## Jupyter Notebook

Open `Public_Data_Pipeline_Change_Detection.ipynb` and run cells in order. In the PostgreSQL section, the notebook installs SQLAlchemy and `psycopg2-binary`, asks for your Neon connection string with a hidden prompt, tests the connection, and demonstrates CREATE, INSERT, SELECT, UPDATE, DELETE, JOIN and aggregation.

Do not save your real connection string in a notebook you plan to share.

## Project structure

- `app.py` — Streamlit frontend
- `database/connection.py` — SQLAlchemy connection to Neon
- `database/schema.py` — PostgreSQL table creation
- `database/repository.py` — saving and retrieving runs and records
- `analytics/data_ingestion.py` — API, CSV, JSON and demo data
- `analytics/data_cleaning.py` — DataFrame cleaning and schema types
- `analytics/schema_detection.py` — added, removed and changed columns
- `analytics/change_analysis.py` — volume and distribution comparison
- `analytics/quarantine.py` — duplicate and incompatible-row quarantine
- `analytics/pipeline.py` — coordinates the pipeline
- `visualizations/charts.py` — Matplotlib and Seaborn charts
- `LINE_BY_LINE_GUIDE.md` — code explanations

## Demo sequence

1. Run Demo Dataset -> No change to establish a baseline.
2. Run Add a field, Remove a field and Change data type.
3. Run Add duplicate to demonstrate quarantine.
4. Inspect schema, distribution, quarantine and run history pages.
5. Review candidate data and explicitly approve it before it is copied to curated storage.

## Thresholds

Category percentage-point change: 20. Numeric mean change: 30%. Record-volume change: 20%.
These are educational demonstration thresholds, not universal data-quality standards.

## Troubleshooting

- Missing `psycopg`: run `pip install psycopg2-binary`; the app explicitly selects the `psycopg2` driver.
- `Connection refused` to localhost: use the Neon hostname from the Neon connection string, not localhost.
- SSL issue: include `sslmode=require`.
- Authentication failure: copy a fresh connection string from Neon and verify its credentials.

## Limitations

This educational project uses inferred data types and fixed thresholds. New columns are reported and can be included in candidate records. Removed columns are reported but do not automatically quarantine every row. The first run establishes the baseline.
