def rewrite_query(q: str) -> str:
    if not q:
        return q

    q = q.lower()

    replacements = {
        "temp": "sea surface temperature",
        "sst value": "numeric sea surface temperature",
        "ocean temp": "sea surface temperature"
    }

    for k,v in replacements.items():
        if k in q:
            q = q.replace(k, v)

    return q











