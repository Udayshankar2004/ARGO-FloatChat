def rewrite_query(q: str) -> str:
    if not q:
        return q

    q = q.lower()

    # Only do word-boundary safe replacements
    replacements = {
        " sst ": " sea surface temperature ",
        "sst value": "numeric sea surface temperature",
        "sst data": "numeric sea surface temperature data"
    }

    for k,v in replacements.items():
        if k in q:
            q = q.replace(k, v)

    return q











