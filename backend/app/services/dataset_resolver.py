def resolve_dataset(query: str) -> dict:
    q = query.lower()

    data_keywords = [
        "value", "numeric", "mean", "average", "data",
        "trend", "series", "last",
        "plot", "graph", "chart",
        "min", "max", "minimum", "maximum",
        "anomaly", "profile", "profiles",
        "download", "csv", "give", "show", "tell"
    ]

    needs_data = any(word in q for word in data_keywords)

    if not needs_data:
        print(f"DEBUG RESOLVER: No data keywords found in '{query}'")
        return {"type": "concept"}

    statistic = "single"

    if "mean" in q or "average" in q:
        statistic = "mean"
    elif "trend" in q or "series" in q or "last" in q:
        statistic = "timeseries"
    elif "plot" in q or "graph" in q or "chart" in q:
        statistic = "plot"
    elif "profile" in q or "profiles" in q:
        statistic = "profile"
    elif "min" in q or "max" in q or "minimum" in q or "maximum" in q:
        statistic = "minmax"
    elif "anomaly" in q:
        statistic = "anomaly"
    elif "download" in q or "csv" in q:
        statistic = "csv"

    location = "default"
    if "india" in q or "arabian" in q:
        location = "india"
    elif "atlantic" in q:
        location = "atlantic"
    elif "pacific" in q:
        location = "pacific"
    elif "equatorial" in q:
        location = "equatorial"

    # Determine dataset type
    if "sst" in q or "sea surface temperature" in q:
        print(f"DEBUG RESOLVER: SST detected - statistic={statistic}, location={location}")
        return {
            "type": "data",
            "dataset": "sst",
            "statistic": statistic,
            "location": location
        }
    
    # Check ARGO first, then determine parameter
    if "argo" in q:
        parameter = "temperature"  # default
        
        # Explicitly check for parameter type
        if "salinity" in q:
            parameter = "salinity"
        elif "oxygen" in q:
            parameter = "oxygen"
        elif "pressure" in q:
            parameter = "pressure"
        elif "temperature" in q:
            parameter = "temperature"
        
        print(f"DEBUG ARGO: query={q}, parameter={parameter}, statistic={statistic}, location={location}")
        
        return {
            "type": "data",
            "dataset": "argo",
            "parameter": parameter,
            "statistic": statistic,
            "location": location
        }
    
    # General ocean/marine data - ONLY if not ARGO
    if "temperature" in q and "profile" in q:
        return {
            "type": "data",
            "dataset": "argo",
            "parameter": "temperature",
            "statistic": "profile",
            "location": location
        }
    
    if "salinity" in q:
        return {
            "type": "data",
            "dataset": "argo",
            "parameter": "salinity",
            "statistic": statistic,
            "location": location
        }
    
    if "oxygen" in q:
        return {
            "type": "data",
            "dataset": "argo",
            "parameter": "oxygen",
            "statistic": statistic,
            "location": location
        }

    return {
        "type": "concept"
    }