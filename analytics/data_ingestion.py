import json
import pandas as pd
import requests


def fetch_api_data(api_url):
    """Fetch JSON records from a public API."""
    response = requests.get(api_url, timeout=30)
    response.raise_for_status()
    data = response.json()

    if isinstance(data, list):
        records = data
    elif isinstance(data, dict):
        list_values = [value for value in data.values() if isinstance(value, list)]
        if not list_values:
            raise ValueError("API response does not contain a list of records.")
        records = list_values[0]
    else:
        raise ValueError("API response must be a JSON list or dictionary.")

    if not records:
        raise ValueError("API returned no records.")

    if not all(isinstance(row, dict) for row in records):
        raise ValueError("Each API record must be a JSON object.")

    return records


def read_uploaded_file(uploaded_file):
    """Read uploaded CSV or JSON data."""
    filename = uploaded_file.name.lower()

    if filename.endswith(".csv"):
        dataframe = pd.read_csv(uploaded_file)
    elif filename.endswith(".json"):
        data = json.load(uploaded_file)
        if isinstance(data, dict):
            list_values = [value for value in data.values() if isinstance(value, list)]
            if not list_values:
                raise ValueError("JSON file does not contain a list of records.")
            data = list_values[0]
        dataframe = pd.DataFrame(data)
    else:
        raise ValueError("Upload a CSV or JSON file.")

    if dataframe.empty:
        raise ValueError("Uploaded file contains no rows.")

    return dataframe.to_dict(orient="records")


def create_demo_data(scenario="No change", number_of_records=100):
    """Create sample data for demonstrating different schema changes."""
    records = []

    for number in range(1, number_of_records + 1):
        record = {
            "record_id": number,
            "category": ["Education", "Technology", "Health"][number % 3],
            "score": (number * 7) % 100,
            "region": ["North", "South", "West"][number % 3]
        }

        if scenario == "Add a field":
            record["source"] = "Demo API"
        elif scenario == "Change data type":
            record["score"] = str(record["score"])
        elif scenario == "Remove a field":
            record.pop("category")

        records.append(record)

    # Add one duplicate row to demonstrate duplicate quarantine.
    if scenario == "Add duplicate":
        records.append(records[-1].copy())

    return records
