import json
import pandas as pd
from sqlalchemy import text
from database.connection import engine


def get_latest_snapshot(source_name):
    """Get the latest schema snapshot for the selected source."""
    query = text("""
        SELECT schema_data, distribution_data, record_count
        FROM schema_snapshots
        WHERE source_name = :source_name
        ORDER BY snapshot_id DESC
        LIMIT 1;
    """)

    with engine.connect() as connection:
        row = connection.execute(
            query, {"source_name": source_name}
        ).mappings().first()

    return dict(row) if row else None


def save_pipeline_result(result):
    """Save run details, snapshots, changes and candidate/quarantined rows."""
    with engine.begin() as connection:
        run_query = text("""
            INSERT INTO pipeline_runs (
                source_name, source_type, status,
                previous_count, current_count,
                candidate_count, quarantined_count,
                volume_change_percent
            )
            VALUES (
                :source_name, :source_type, :status,
                :previous_count, :current_count,
                :candidate_count, :quarantined_count,
                :volume_change_percent
            )
            RETURNING run_id;
        """)

        run_id = connection.execute(run_query, {
            "source_name": result["source_name"],
            "source_type": result["source_type"],
            "status": result["status"],
            "previous_count": result["previous_count"],
            "current_count": result["current_count"],
            "candidate_count": result["candidate_count"],
            "quarantined_count": result["quarantined_count"],
            "volume_change_percent": result["volume_change_percent"]
        }).scalar_one()

        connection.execute(text("""
            INSERT INTO schema_snapshots
                (run_id, source_name, schema_data, distribution_data, record_count)
            VALUES
                (:run_id, :source_name, CAST(:schema_data AS JSONB),
                 CAST(:distribution_data AS JSONB), :record_count);
        """), {
            "run_id": run_id,
            "source_name": result["source_name"],
            "schema_data": json.dumps(result["schema"]),
            "distribution_data": json.dumps(result["distribution"]),
            "record_count": result["current_count"]
        })

        for change in result["changes"]:
            connection.execute(text("""
                INSERT INTO change_reports (run_id, change_type, details)
                VALUES (:run_id, :change_type, CAST(:details AS JSONB));
            """), {
                "run_id": run_id,
                "change_type": change["change_type"],
                "details": json.dumps(change["details"], default=str)
            })

        for record in result["candidate_records"]:
            connection.execute(text("""
                INSERT INTO candidate_records (run_id, record_data)
                VALUES (:run_id, CAST(:record_data AS JSONB));
            """), {
                "run_id": run_id,
                "record_data": json.dumps(record, default=str)
            })

        for item in result["quarantined_records"]:
            connection.execute(text("""
                INSERT INTO quarantined_records (run_id, record_data, reason)
                VALUES (:run_id, CAST(:record_data AS JSONB), :reason);
            """), {
                "run_id": run_id,
                "record_data": json.dumps(item["record"], default=str),
                "reason": item["reason"]
            })

    return run_id


def get_run_history():
    query = text("""
        SELECT run_id, source_name, source_type, run_time, status,
               previous_count, current_count, candidate_count,
               quarantined_count, volume_change_percent
        FROM pipeline_runs
        ORDER BY run_id DESC;
    """)
    with engine.connect() as connection:
        rows = connection.execute(query).mappings().all()
    return pd.DataFrame([dict(row) for row in rows])


def get_run_changes(run_id):
    query = text("""
        SELECT change_type, details
        FROM change_reports
        WHERE run_id = :run_id
        ORDER BY change_id;
    """)
    with engine.connect() as connection:
        rows = connection.execute(query, {"run_id": run_id}).mappings().all()
    return pd.DataFrame([dict(row) for row in rows])


def get_run_records(table_name, run_id):
    allowed_tables = {
        "candidate_records",
        "curated_records",
        "quarantined_records"
    }
    if table_name not in allowed_tables:
        raise ValueError("Invalid table name.")

    query = text(
        f"SELECT * FROM {table_name} WHERE run_id = :run_id ORDER BY 1;"
    )
    with engine.connect() as connection:
        rows = connection.execute(query, {"run_id": run_id}).mappings().all()
    return [dict(row) for row in rows]


def approve_candidate_run(run_id):
    """Move candidate rows into curated storage after explicit approval."""
    with engine.begin() as connection:
        status = connection.execute(text("""
            SELECT status FROM pipeline_runs WHERE run_id = :run_id;
        """), {"run_id": run_id}).scalar_one_or_none()

        if status is None:
            raise ValueError("Pipeline run was not found.")

        if status == "Approved":
            return 0

        count = connection.execute(text("""
            INSERT INTO curated_records (run_id, record_data)
            SELECT run_id, record_data
            FROM candidate_records
            WHERE run_id = :run_id;
        """), {"run_id": run_id}).rowcount

        connection.execute(text("""
            UPDATE pipeline_runs
            SET status = 'Approved'
            WHERE run_id = :run_id;
        """), {"run_id": run_id})

    return count
