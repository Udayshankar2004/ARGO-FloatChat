def resolve_dataset(query: str) -> dict:
    q = query.lower()

    data_keywords = [
        "value", "numeric", "mean", "average", "data",
        "trend", "series", "last",
        "plot", "graph", "chart",
        "min", "max", "minimum", "maximum",
        "anomaly",
        "download", "csv"
    ]

    needs_data = any(word in q for word in data_keywords)

    if not needs_data:
        return {"type": "concept"}

    statistic = "single"

    if "mean" in q or "average" in q:
        statistic = "mean"
    elif "trend" in q or "series" in q or "last" in q:
        statistic = "timeseries"
    elif "plot" in q or "graph" in q or "chart" in q:
        statistic = "plot"
    elif "min" in q or "max" in q or "minimum" in q or "maximum" in q:
        statistic = "minmax"
    elif "anomaly" in q:
        statistic = "anomaly"
    elif "download" in q or "csv" in q:
        statistic = "csv"

    location = "default"
    if "india" in q:
        location = "india"
    elif "atlantic" in q:
        location = "atlantic"
    elif "pacific" in q:
        location = "pacific"

    if "sst" in q or "sea surface temperature" in q:
        return {
            "type": "data",
            "dataset": "sst",
            "statistic": statistic,
            "location": location
        }

    return {
        "type": "data",
        "status": "not_supported",
        "message": "This variable is not supported yet."
    }