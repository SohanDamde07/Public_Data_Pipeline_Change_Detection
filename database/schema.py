from sqlalchemy import text
from database.connection import engine


def create_tables():
    """Create the tables required by the pipeline."""
    queries = [
        """
        CREATE TABLE IF NOT EXISTS pipeline_runs (
            run_id SERIAL PRIMARY KEY,
            source_name TEXT NOT NULL,
            source_type TEXT NOT NULL,
            run_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status TEXT NOT NULL,
            previous_count INTEGER DEFAULT 0,
            current_count INTEGER DEFAULT 0,
            candidate_count INTEGER DEFAULT 0,
            quarantined_count INTEGER DEFAULT 0,
            volume_change_percent DOUBLE PRECISION DEFAULT 0
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS schema_snapshots (
            snapshot_id SERIAL PRIMARY KEY,
            run_id INTEGER REFERENCES pipeline_runs(run_id) ON DELETE CASCADE,
            source_name TEXT NOT NULL,
            schema_data JSONB NOT NULL,
            distribution_data JSONB NOT NULL,
            record_count INTEGER NOT NULL
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS change_reports (
            change_id SERIAL PRIMARY KEY,
            run_id INTEGER REFERENCES pipeline_runs(run_id) ON DELETE CASCADE,
            change_type TEXT NOT NULL,
            details JSONB NOT NULL
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS candidate_records (
            candidate_id SERIAL PRIMARY KEY,
            run_id INTEGER REFERENCES pipeline_runs(run_id) ON DELETE CASCADE,
            record_data JSONB NOT NULL
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS curated_records (
            curated_id SERIAL PRIMARY KEY,
            run_id INTEGER REFERENCES pipeline_runs(run_id),
            record_data JSONB NOT NULL,
            approved_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS quarantined_records (
            quarantine_id SERIAL PRIMARY KEY,
            run_id INTEGER REFERENCES pipeline_runs(run_id) ON DELETE CASCADE,
            record_data JSONB NOT NULL,
            reason TEXT NOT NULL
        );
        """
    ]

    with engine.begin() as connection:
        for query in queries:
            connection.execute(text(query))

    print("All pipeline database tables are ready.")
