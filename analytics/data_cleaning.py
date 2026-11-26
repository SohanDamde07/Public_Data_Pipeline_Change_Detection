import re
import pandas as pd


def clean_column_names(dataframe):
    """Convert column names to lowercase underscore format."""
    dataframe = dataframe.copy()
    dataframe.columns = [
        re.sub(
            r"_+",
            "_",
            re.sub(r"[^a-zA-Z0-9]+", "_", str(column).strip().lower())
        ).strip("_")
        for column in dataframe.columns
    ]

    if dataframe.columns.duplicated().any():
        raise ValueError("Duplicate column names found after standardisation.")

    return dataframe


def get_column_type(series):
    """Return a simple type label for schema comparison."""
    values = series.dropna()

    if values.empty:
        return "empty"
    if pd.api.types.is_bool_dtype(series):
        return "boolean"
    if pd.api.types.is_integer_dtype(series):
        return "integer"
    if pd.api.types.is_float_dtype(series):
        return "numeric"
    if pd.api.types.is_datetime64_any_dtype(series):
        return "datetime"

    if all(isinstance(value, bool) for value in values):
        return "boolean"
    if all(isinstance(value, int) and not isinstance(value, bool) for value in values):
        return "integer"
    if all(isinstance(value, (int, float)) and not isinstance(value, bool) for value in values):
        return "numeric"
    if all(isinstance(value, (dict, list)) for value in values):
        return "object"

    return "string"


def get_schema(dataframe):
    return {
        column: get_column_type(dataframe[column])
        for column in dataframe.columns
    }


def clean_records(records):
    """Convert incoming records to a standardised DataFrame."""
    dataframe = pd.DataFrame(records)

    if dataframe.empty:
        raise ValueError("No records to process.")

    return clean_column_names(dataframe)
