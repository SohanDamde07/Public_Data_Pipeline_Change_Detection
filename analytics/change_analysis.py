import numpy as np
import pandas as pd


def build_distribution(dataframe):
    """Calculate category percentages and numeric summary statistics."""
    distribution = {}

    for column in dataframe.columns:
        series = dataframe[column]
        numeric = pd.to_numeric(series, errors="coerce")

        # Treat a column as numeric when all non-missing values convert.
        if series.notna().sum() > 0 and numeric.notna().sum() == series.notna().sum():
            distribution[column] = {
                "type": "numeric",
                "count": int(numeric.notna().sum()),
                "mean": float(numeric.mean()),
                "minimum": float(numeric.min()),
                "maximum": float(numeric.max())
            }
        else:
            percentages = (
                series.fillna("Missing")
                .astype(str)
                .value_counts(normalize=True) * 100
            )
            distribution[column] = {
                "type": "category",
                "percentages": {
                    str(key): round(float(value), 2)
                    for key, value in percentages.items()
                }
            }

    return distribution


def compare_distributions(previous, current, category_threshold=20, numeric_threshold=30):
    """Flag large changes in category percentage or numeric mean."""
    changes = []

    if not previous:
        return [{
            "change_type": "Initial Distribution",
            "details": {"message": "First run; baseline distribution created."}
        }]

    for column in set(previous) & set(current):
        old = previous[column]
        new = current[column]

        if old["type"] != new["type"]:
            continue

        if old["type"] == "category":
            old_values = old.get("percentages", {})
            new_values = new.get("percentages", {})

            for category in set(old_values) | set(new_values):
                old_pct = old_values.get(category, 0)
                new_pct = new_values.get(category, 0)
                difference = round(new_pct - old_pct, 2)

                if abs(difference) >= category_threshold:
                    changes.append({
                        "change_type": "Category Distribution Shift",
                        "details": {
                            "column": column,
                            "category": category,
                            "previous_percent": old_pct,
                            "current_percent": new_pct,
                            "difference_percentage_points": difference
                        }
                    })

        elif old["type"] == "numeric":
            old_mean = old.get("mean", 0)
            new_mean = new.get("mean", 0)

            if old_mean != 0:
                change_pct = ((new_mean - old_mean) / abs(old_mean)) * 100

                if abs(change_pct) >= numeric_threshold:
                    changes.append({
                        "change_type": "Numeric Distribution Shift",
                        "details": {
                            "column": column,
                            "previous_mean": round(old_mean, 2),
                            "current_mean": round(new_mean, 2),
                            "change_percent": round(change_pct, 2)
                        }
                    })

    if not changes:
        changes.append({
            "change_type": "Distribution Stable",
            "details": {"message": "No configured distribution threshold was crossed."}
        })

    return changes


def calculate_volume_change(previous_count, current_count):
    if previous_count == 0:
        return 0.0
    return round(
        ((current_count - previous_count) / previous_count) * 100,
        2
    )
