import json
import math
import numbers

import pandas as pd

from analytics.data_cleaning import get_column_type


def _is_missing(value):
    """Return True for scalar missing values without failing on lists/dicts."""
    if value is None:
        return True

    try:
        missing = pd.isna(value)
        # pd.isna(list/dict) can return an array; those are not scalar nulls.
        if hasattr(missing, "__iter__"):
            return False
        return bool(missing)
    except (TypeError, ValueError):
        return False


def value_matches_type(value, expected_type):
    """Check compatibility with a previous schema, accepting numeric strings.

    CSV columns containing one invalid value (for example, "Unknown") are
    commonly loaded entirely as strings by Pandas. Valid values such as "110"
    must still pass an earlier integer schema check.
    """
    if _is_missing(value):
        return True

    if expected_type == "empty":
        return True

    if expected_type == "string":
        return isinstance(value, str)

    if expected_type == "boolean":
        return isinstance(value, (bool,))

    if expected_type == "integer":
        if isinstance(value, numbers.Integral) and not isinstance(value, bool):
            return True
        # Pandas may represent an integer column as floats when nulls exist.
        if isinstance(value, numbers.Real) and not isinstance(value, bool):
            try:
                return math.isfinite(float(value)) and float(value).is_integer()
            except (TypeError, ValueError, OverflowError):
                return False
        if isinstance(value, str):
            try:
                int(value.strip())
                return bool(value.strip())
            except (TypeError, ValueError):
                return False
        return False

    if expected_type == "numeric":
        if isinstance(value, numbers.Real) and not isinstance(value, bool):
            return True
        if isinstance(value, str):
            try:
                return math.isfinite(float(value.strip()))
            except (TypeError, ValueError):
                return False
        return False

    if expected_type == "object":
        return isinstance(value, (dict, list))

    if expected_type == "datetime":
        return (
            hasattr(value, "year")
            and hasattr(value, "month")
            and hasattr(value, "day")
        )

    # Preserve the existing behaviour for unknown schema labels.
    return True


def _normalise_compatible_numeric_values(record, previous_schema):
    """Convert valid numeric strings back to the previous schema's type."""
    for column, expected_type in previous_schema.items():
        value = record.get(column)
        try:
            if expected_type == "integer":
                if isinstance(value, str) and value.strip():
                    record[column] = int(value.strip())
                elif isinstance(value, numbers.Real) and not isinstance(value, bool):
                    if math.isfinite(float(value)) and float(value).is_integer():
                        record[column] = int(value)
            elif expected_type == "numeric" and isinstance(value, str) and value.strip():
                record[column] = float(value.strip())
        except (TypeError, ValueError):
            # Invalid values are retained for the quarantine record.
            pass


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
            _normalise_compatible_numeric_values(record, previous_schema)
            candidate_records.append(record)

    return candidate_records, quarantined_records
