def compare_schemas(previous_schema, current_schema):
    """Detect columns added, removed or changed in type."""
    changes = []

    if not previous_schema:
        return [{
            "change_type": "Initial Schema",
            "details": {
                "message": "First run for this source; baseline schema created."
            }
        }]

    old_columns = set(previous_schema)
    new_columns = set(current_schema)

    added = sorted(new_columns - old_columns)
    removed = sorted(old_columns - new_columns)

    if added:
        changes.append({
            "change_type": "Added Columns",
            "details": {"columns": added}
        })

    if removed:
        changes.append({
            "change_type": "Removed Columns",
            "details": {"columns": removed}
        })

    changed_types = {}
    for column in sorted(old_columns & new_columns):
        if previous_schema[column] != current_schema[column]:
            changed_types[column] = {
                "previous_type": previous_schema[column],
                "current_type": current_schema[column]
            }

    if changed_types:
        changes.append({
            "change_type": "Changed Data Types",
            "details": changed_types
        })

    if not added and not removed and not changed_types:
        changes.append({
            "change_type": "Schema Unchanged",
            "details": {"message": "No schema changes detected."}
        })

    return changes
