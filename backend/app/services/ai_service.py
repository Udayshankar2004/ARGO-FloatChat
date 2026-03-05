def get_ai_response(query: str) -> str:
    """
    Provides informative responses about marine science concepts and ARGO data.
    In production, this would call an LLM API.
    """
    q = query.lower()
    
    # ARGO-specific responses
    if "argo" in q:
        if "float" in q:
            return (
                "ARGO floats are autonomous profiling floats that measure ocean temperature and salinity profiles. "
                "They drift at a parking depth (~1000m) and periodically dive to 2000m, then resurface while measuring data. "
                "The ARGO program has ~4,000 active floats providing real-time global ocean observations. "
                "Each float can take ~500 profiles over its 4-5 year lifetime and transmits data via satellite."
            )
        elif "profile" in q or "profiles" in q:
            return (
                "ARGO profiles are vertical measurements of ocean temperature and salinity from surface to 2000 meters depth. "
                "Each profile contains ~100 depth levels. Profiles help scientists understand water masses, ocean circulation, "
                "and heat content. Typical profile depths: 0m (surface), 10m, 50m, 100m, 250m, 500m, 1000m, 2000m."
            )
        else:
            return (
                "ARGO is a global array of 4,000+ autonomous floats that collect temperature and salinity profiles from the world's oceans. "
                "ARGO data is freely available and used for weather forecasting, climate research, and oceanographic studies. "
                "Key parameters: Temperature (°C), Salinity (PSU), Pressure (dbar), Oxygen (mmol/kg)."
            )
    
    # Salinity responses
    if "salinity" in q:
        return (
            "Salinity is the amount of dissolved salt in seawater, measured in PSU (Practical Salinity Units). "
            "Ocean salinity typically ranges from 34-35 PSU. Variations are caused by evaporation, precipitation, river discharge, and ice melt. "
            "ARGO floats measure salinity to understand ocean circulation, water mass properties, and freshwater inputs."
        )
    
    # Oxygen responses
    if "oxygen" in q:
        return (
            "Dissolved oxygen (DO) in seawater is measured in mmol/kg or ml/l. Oxygen concentrations decrease with depth due to limited atmospheric contact. "
            "Low oxygen zones (hypoxia) can form in stagnant waters. ARGO floats equipped with oxygen sensors help track oxygen distribution "
            "and identify oxygen minimum zones important for marine life."
        )
    
    # Temperature profiles
    if "temperature" in q and "depth" in q:
        return (
            "Ocean temperature varies with depth - warmest at surface (tropics: 25-30°C) and coldest at depth (~0-4°C). "
            "The thermocline is the layer where temperature drops rapidly (usually 200-1000m depth). "
            "ARGO profiles show complete temperature structure from surface to 2000m depth."
        )
    
    # Sea Surface Temperature
    if "sea surface temperature" in q or "sst" in q:
        return (
            "Sea Surface Temperature (SST) is the temperature of the ocean's surface layer, "
            "typically measured within the top few meters. SST is crucial for understanding "
            "ocean-atmosphere interactions, weather patterns, and marine ecosystems. "
            "Global SST typically ranges from -2°C in polar regions to 30°C in tropical areas. "
            "SST data is collected via satellites, buoys, and ships. "
            "\n\nExample: The NOAA OISST dataset provides daily global SST at 0.25° resolution."
        )
    
    # Ocean/marine general
    if "ocean" in q or "marine" in q or "sea" in q:
        return (
            f"Marine science question detected: '{query}'\n\n"
            "This system can provide information about ARGO float data, ocean parameters "
            "(temperature, salinity, oxygen), marine datasets, and oceanographic concepts. "
            "Try asking about:\n"
            "- ARGO temperature profiles\n"
            "- Ocean salinity data\n"
            "- Dissolved oxygen levels\n"
            "- Sea surface temperature\n"
            "- Water mass properties"
        )
    
    return (
        f"Response for marine query: '{query}'\n\n"
        "This system specializes in ARGO float data and ocean observations. "
        "In production, this would connect to a large language model trained on marine science literature. "
        "For specific data, try: 'Show ARGO temperature profiles', 'What is ocean salinity?', etc."
    )
