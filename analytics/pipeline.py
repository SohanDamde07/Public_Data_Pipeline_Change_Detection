import pandas as pd

from analytics.data_cleaning import clean_records, get_schema
from analytics.schema_detection import compare_schemas
from analytics.change_analysis import build_distribution, compare_distributions, calculate_volume_change
from analytics.quarantine import split_records


def run_pipeline(records, source_name, source_type, previous_snapshot=None):
    """Run all pipeline stages and return the analysis results."""
    dataframe = clean_records(records)

    current_schema = get_schema(dataframe)
    current_distribution = build_distribution(dataframe)

    previous_schema = {}
    previous_distribution = {}
    previous_count = 0

    if previous_snapshot:
        previous_schema = previous_snapshot["schema_data"]
        previous_distribution = previous_snapshot["distribution_data"]
        previous_count = previous_snapshot["record_count"]

    schema_changes = compare_schemas(previous_schema, current_schema)
    distribution_changes = compare_distributions(
        previous_distribution,
        current_distribution
    )

    volume_change = calculate_volume_change(
        previous_count,
        len(dataframe)
    )

    changes = schema_changes + distribution_changes
    if previous_snapshot:
        changes.append({
            "change_type": "Record Volume",
            "details": {
                "previous_count": previous_count,
                "current_count": len(dataframe),
                "change_percent": volume_change
            }
        })

    candidate_records, quarantined_records = split_records(
        dataframe,
        previous_schema
    )

    # Flag the run for review when meaningful changes are detected.
    review_types = {
        "Added Columns",
        "Removed Columns",
        "Changed Data Types",
        "Category Distribution Shift",
        "Numeric Distribution Shift"
    }

    review_required = any(
        item["change_type"] in review_types for item in changes
    ) or abs(volume_change) >= 20

    status = "Review Required" if review_required else "Ready for Approval"

    return {
        "source_name": source_name,
        "source_type": source_type,
        "status": status,
        "previous_count": int(previous_count),
        "current_count": int(len(dataframe)),
        "candidate_count": len(candidate_records),
        "quarantined_count": len(quarantined_records),
        "volume_change_percent": volume_change,
        "schema": current_schema,
        "distribution": current_distribution,
        "changes": changes,
        "candidate_records": candidate_records,
        "quarantined_records": quarantined_records
    }
