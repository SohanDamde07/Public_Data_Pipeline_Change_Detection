import json
import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt

from database.connection import test_connection
from database.schema import create_tables
from database.repository import (
    get_latest_snapshot,
    save_pipeline_result,
    get_run_history,
    get_run_changes,
    get_run_records,
    approve_candidate_run
)
from analytics.data_ingestion import (
    fetch_api_data,
    read_uploaded_file,
    create_demo_data
)
from analytics.pipeline import run_pipeline
from visualizations.charts import record_volume_chart, numeric_distribution_chart


st.set_page_config(
    page_title="Public Data Pipeline Change Detection",
    page_icon="🔎",
    layout="wide"
)

st.title("Public Data Pipeline Change Detection")
st.caption(
    "Detect schema, volume and distribution changes before updating curated data."
)

# Test database and create tables.
try:
    test_connection()
    create_tables()
except Exception as error:
    st.error(f"PostgreSQL setup error: {error}")
    st.info("Check the PostgreSQL service and DATABASE_URL in your .env file.")
    st.stop()

history = get_run_history()

st.sidebar.title("Navigation")
page = st.sidebar.radio(
    "Choose a page",
    [
        "Overview",
        "Run Pipeline",
        "Schema Changes",
        "Distribution Analysis",
        "Quarantine",
        "Approval and Curated Data",
        "Run History"
    ]
)


def display_changes(changes_df):
    if changes_df.empty:
        st.info("No change records found.")
    else:
        view = changes_df.copy()
        view["details"] = view["details"].apply(
            lambda value: json.dumps(value, default=str)
        )
        st.dataframe(view, use_container_width=True, hide_index=True)


if page == "Overview":
    st.header("Pipeline Overview")

    if history.empty:
        st.info("No pipeline runs yet. Open Run Pipeline to start.")
    else:
        latest = history.iloc[0]

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Previous Records", int(latest["previous_count"]))
        c2.metric("Current Records", int(latest["current_count"]))
        c3.metric("Candidate Records", int(latest["candidate_count"]))
        c4.metric("Quarantined Records", int(latest["quarantined_count"]))

        st.subheader("Record Volume History")
        fig = record_volume_chart(history)
        st.pyplot(fig)
        plt.close(fig)

        st.subheader("Recent Runs")
        st.dataframe(history.head(10), use_container_width=True, hide_index=True)


elif page == "Run Pipeline":
    st.header("Run Data Pipeline")

    source_choice = st.radio(
        "Select data source",
        ["Demo Dataset", "Public API", "Upload CSV / JSON"],
        horizontal=True
    )

    records = None
    source_name = ""
    source_type = ""

    if source_choice == "Demo Dataset":
        scenario = st.selectbox(
            "Demo scenario",
            [
                "No change",
                "Add a field",
                "Remove a field",
                "Change data type",
                "Add duplicate"
            ]
        )
        number_of_records = st.slider(
            "Number of records",
            min_value=50,
            max_value=500,
            value=100,
            step=50
        )
        st.caption(
            "First run 'No change' to create a baseline. Then try another scenario."
        )

        if st.button("Run Demo Pipeline", type="primary"):
            records = create_demo_data(scenario, number_of_records)
            source_name = "Public Data Demo"
            source_type = "Demo"

    elif source_choice == "Public API":
        api_url = st.text_input(
            "API URL",
            "https://jsonplaceholder.typicode.com/posts"
        )
        if st.button("Fetch API and Run Pipeline", type="primary"):
            try:
                records = fetch_api_data(api_url)
                source_name = api_url
                source_type = "API"
            except Exception as error:
                st.error(f"API ingestion error: {error}")

    else:
        uploaded_file = st.file_uploader(
            "Upload CSV or JSON",
            type=["csv", "json"]
        )
        if st.button("Process Uploaded File", type="primary"):
            if uploaded_file is None:
                st.warning("Choose a file first.")
            else:
                try:
                    records = read_uploaded_file(uploaded_file)
                    source_name = uploaded_file.name
                    source_type = "File"
                except Exception as error:
                    st.error(f"File reading error: {error}")

    if records is not None:
        try:
            previous_snapshot = get_latest_snapshot(source_name)
            result = run_pipeline(
                records,
                source_name,
                source_type,
                previous_snapshot
            )
            run_id = save_pipeline_result(result)

            st.success(f"Pipeline completed. Run ID: {run_id}")
            st.write("Run status:", result["status"])

            c1, c2, c3 = st.columns(3)
            c1.metric("Current Records", result["current_count"])
            c2.metric("Candidate Records", result["candidate_count"])
            c3.metric("Quarantined Records", result["quarantined_count"])

            st.subheader("Detected Changes")
            display_changes(pd.DataFrame(result["changes"]))

            st.subheader("Current Data Preview")
            st.dataframe(pd.DataFrame(records).head(10), use_container_width=True)

            st.info(
                "Records are saved as candidates. Use Approval and Curated Data "
                "to approve them before updating the curated dataset."
            )
        except Exception as error:
            st.error(f"Pipeline failed: {error}")


elif page == "Schema Changes":
    st.header("Schema Change Reports")
    if history.empty:
        st.info("No runs available.")
    else:
        run_id = st.selectbox("Select run ID", history["run_id"].tolist())
        changes = get_run_changes(int(run_id))
        schema_types = [
            "Initial Schema", "Added Columns", "Removed Columns",
            "Changed Data Types", "Schema Unchanged"
        ]
        if not changes.empty:
            changes = changes[changes["change_type"].isin(schema_types)]
        display_changes(changes)


elif page == "Distribution Analysis":
    st.header("Distribution Analysis")
    if history.empty:
        st.info("No runs available.")
    else:
        run_id = st.selectbox("Select run ID", history["run_id"].tolist())
        changes = get_run_changes(int(run_id))
        if not changes.empty:
            mask = changes["change_type"].str.contains(
                "Distribution|Record Volume", case=False, regex=True
            )
            changes = changes[mask]
        display_changes(changes)

        candidates = get_run_records("candidate_records", int(run_id))
        if candidates:
            dataframe = pd.DataFrame([
                item["record_data"] for item in candidates
            ])
            numeric_columns = dataframe.select_dtypes(include="number").columns.tolist()

            if numeric_columns:
                selected_column = st.selectbox(
                    "Numeric column",
                    numeric_columns
                )
                fig = numeric_distribution_chart(dataframe, selected_column)
                st.pyplot(fig)
                plt.close(fig)

            category_columns = [
                column for column in dataframe.columns
                if column not in numeric_columns
                and dataframe[column].nunique(dropna=True) <= 20
            ]
            if category_columns:
                selected_category = st.selectbox(
                    "Category column",
                    category_columns
                )
                st.bar_chart(dataframe[selected_category].astype(str).value_counts())


elif page == "Quarantine":
    st.header("Quarantined Records")
    if history.empty:
        st.info("No runs available.")
    else:
        run_id = st.selectbox("Select run ID", history["run_id"].tolist())
        quarantined = get_run_records("quarantined_records", int(run_id))

        if quarantined:
            quarantine_df = pd.DataFrame([
                {
                    "Record": item["record_data"],
                    "Reason": item["reason"]
                }
                for item in quarantined
            ])
            st.dataframe(quarantine_df, use_container_width=True)
            st.download_button(
                "Download quarantine CSV",
                quarantine_df.to_csv(index=False).encode("utf-8"),
                file_name=f"quarantine_run_{run_id}.csv",
                mime="text/csv"
            )
        else:
            st.success("No records were quarantined for this run.")


elif page == "Approval and Curated Data":
    st.header("Review and Approve Candidate Data")
    if history.empty:
        st.info("No pipeline runs available.")
    else:
        pending = history[history["status"] != "Approved"]
        if pending.empty:
            st.success("All available runs have been approved.")
        else:
            run_id = st.selectbox(
                "Select a run to review",
                pending["run_id"].tolist()
            )
            candidates = get_run_records("candidate_records", int(run_id))
            st.write("Candidate record count:", len(candidates))

            if candidates:
                candidate_df = pd.DataFrame([
                    item["record_data"] for item in candidates
                ])
                st.dataframe(candidate_df.head(20), use_container_width=True)

            st.warning(
                "Approve only after reviewing the schema, distribution and "
                "quarantined-record reports for this run."
            )

            confirm = st.checkbox(
                "I reviewed this run and want to add its candidate records to curated data."
            )
            if st.button("Approve and Update Curated Dataset", disabled=not confirm):
                inserted = approve_candidate_run(int(run_id))
                st.success(
                    f"Run approved. {inserted} records copied into curated storage."
                )


elif page == "Run History":
    st.header("Pipeline Run History")
    if history.empty:
        st.info("No pipeline runs yet.")
    else:
        st.dataframe(history, use_container_width=True, hide_index=True)
        st.download_button(
            "Download run history CSV",
            history.to_csv(index=False).encode("utf-8"),
            file_name="pipeline_run_history.csv",
            mime="text/csv"
        )
