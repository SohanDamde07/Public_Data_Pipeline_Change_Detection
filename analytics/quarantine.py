import json
import pandas as pd
from analytics.data_cleaning import get_column_type


def value_matches_type(value, expected_type):
    """Check whether a value is compatible with a previous schema type."""
    if pd.isna(value):
        return True
    if expected_type == "empty":
        return True
    if expected_type == "string":
        return isinstance(value, str)
    if expected_type == "boolean":
        return isinstance(value, bool)
    if expected_type == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected_type == "numeric":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected_type == "object":
        return isinstance(value, (dict, list))
    if expected_type == "datetime":
        return hasattr(value, "year") and hasattr(value, "month") and hasattr(value, "day")
    return True


def split_records(dataframe, previous_schema):
    """Separate duplicate and type-incompatible rows from candidate rows."""
    candidate_records = []
    quarantined_records = []
    seen = set()

    for _, row in dataframe.iterrows():
        record = row.where(pd.notna(row), None).to_dict()
        row_key = json.dumps(record, sort_keys=True, default=str)

        if row_key in seen:
            quarantined_records.append({
                "record": record,
                "reason": "Duplicate record"
            })
            continue

        seen.add(row_key)
        reasons = []

        for column, old_type in previous_schema.items():
            if column in dataframe.columns:
                if not value_matches_type(record.get(column), old_type):
                    reasons.append(
                        f"{column} does not match previous type {old_type}"
                    )

        if reasons:
            quarantined_records.append({
                "record": record,
                "reason": "; ".join(reasons)
            })
        else:
            candidate_records.append(record)

    return candidate_records, quarantined_records
