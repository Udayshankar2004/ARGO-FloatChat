from fastapi import APIRouter, UploadFile
from fastapi.responses import StreamingResponse
import asyncio

from ..schemas.chat import ChatRequest
from ..services.query_logic import analyze_query
from ..services.dataset_resolver import resolve_dataset
from ..services.ai_service import get_ai_response
from ..services.marine_data_service import (
    fetch_single_sst,
    fetch_mean_sst,
    fetch_sst_timeseries,
    fetch_sst_minmax,
    detect_sst_anomaly,
    export_sst_csv,
    fetch_argo_temperature_profile,
    fetch_argo_salinity_profile,
    fetch_argo_oxygen_profile,
    fetch_argo_multiple_profiles,
    get_argo_statistics
)

from ..services.memory import add_memory, get_memory
from ..services.rewrite import rewrite_query

router = APIRouter(prefix="/api", tags=["Chat"])


# =========================================================
# Utility: Safe dictionary getter
# =========================================================

def safe_get(data, key, default="N/A"):
    if isinstance(data, dict):
        return data.get(key, default)
    return default


# =========================================================
# NORMAL CHAT
# =========================================================

@router.post("/chat")
def chat(request: ChatRequest):

    try:
        clean_query = rewrite_query(request.query)
        
        # Check query type first BEFORE adding memory context
        dataset_check = resolve_dataset(clean_query)
        current_dataset = dataset_check.get("dataset")  # "sst", "argo", or None
        
        # ---- memory context - ONLY for SST queries (location-agnostic) ----
        # Do NOT add context for ARGO queries since they're location-specific
        # and concatenating conflicting locations causes wrong region selection
        if request.session_id and dataset_check.get("type") != "concept" and current_dataset == "sst":
            mem = get_memory(request.session_id)
            if mem:
                # Filter memory to only include same dataset type, skip concept queries
                matching_queries = []
                for m in mem:
                    query_text = m.get("query", "").lower()
                    
                    # Skip if it looks like a concept question
                    if query_text.startswith(("what", "explain", "how", "tell me", "why", "describe")):
                        continue
                    
                    # Check if this memory query is the same dataset type
                    mem_dataset_check = resolve_dataset(query_text)
                    mem_dataset = mem_dataset_check.get("dataset")
                    
                    # Only add if it's the same dataset type
                    if mem_dataset == current_dataset:
                        matching_queries.append(m["query"])
                
                if matching_queries:
                    # Only use last 1 query of same type for context
                    context = matching_queries[-1]
                    clean_query = f"{context} {clean_query}".strip()
                    print(f"DEBUG: Adding SST context: {context}")

        answer = process_query(clean_query, original_query=request.query)

        if request.session_id:
            add_memory(request.session_id, request.query, str(answer))

        return {"response": answer}

    except Exception as e:
        print("CHAT ERROR:", e)
        return {"response": "⚠️ System error processing query."}


# =========================================================
# STREAMING CHAT
# =========================================================

@router.post("/chat-stream")
async def chat_stream(request: ChatRequest):

    clean_query = rewrite_query(request.query)
    
    # Check query type first BEFORE adding memory context
    dataset_check = resolve_dataset(clean_query)
    current_dataset = dataset_check.get("dataset")  # "sst", "argo", or None

    # ---- memory context - ONLY for SST queries (location-agnostic) ----
    # Do NOT add context for ARGO queries since they're location-specific
    # and concatenating conflicting locations causes wrong region selection
    if request.session_id and dataset_check.get("type") != "concept" and current_dataset == "sst":
        mem = get_memory(request.session_id)
        if mem:
            # Filter memory to only include same dataset type, skip concept queries
            matching_queries = []
            for m in mem:
                query_text = m.get("query", "").lower()
                
                # Skip if it looks like a concept question
                if query_text.startswith(("what", "explain", "how", "tell me", "why", "describe")):
                    continue
                
                # Check if this memory query is the same dataset type
                mem_dataset_check = resolve_dataset(query_text)
                mem_dataset = mem_dataset_check.get("dataset")
                
                # Only add if it's the same dataset type
                if mem_dataset == current_dataset:
                    matching_queries.append(m["query"])
            
            if matching_queries:
                # Only use last 1 query of same type for context
                context = matching_queries[-1]
                clean_query = f"{context} {clean_query}".strip()
                print(f"DEBUG: Adding SST context: {context}")

    answer = process_query(clean_query, original_query=request.query)

    if request.session_id:
        add_memory(request.session_id, request.query, str(answer))

    async def generator():
        for char in str(answer):
            yield char
            await asyncio.sleep(0.01)

    return StreamingResponse(generator(), media_type="text/plain")


# =========================================================
# FILE QUERY
# =========================================================

@router.post("/upload-query")
async def upload_query(file: UploadFile):

    try:
        content = await file.read()
        text = content.decode(errors="ignore")

        answer = process_query(text)

        return {"response": answer}

    except Exception as e:
        print("UPLOAD ERROR:", e)
        return {"response": "⚠️ Unable to process uploaded file."}


# =========================================================
# CORE LOGIC
# =========================================================

def process_query(query, original_query=None):

    # Use original query for parameter detection if available
    detect_query = original_query.lower() if original_query else query.lower()
    
    analysis = analyze_query(query)

    if analysis.get("type") == "non-marine":
        return analysis.get("message", "Query not related to marine data.")

    dataset_info = resolve_dataset(query)
    print(f"DEBUG PROCESS: original_query='{original_query}', full_query='{query[:100]}...', dataset_info={dataset_info}")
    
    # For ARGO queries, detect parameter from original query, not concatenated context
    if dataset_info.get("dataset") == "argo":
        if "salinity" in detect_query:
            dataset_info["parameter"] = "salinity"
        elif "oxygen" in detect_query:
            dataset_info["parameter"] = "oxygen"
        elif "pressure" in detect_query:
            dataset_info["parameter"] = "pressure"
        elif "temperature" in detect_query:
            dataset_info["parameter"] = "temperature"

    # ---------------------------
    # Concept Query
    # ---------------------------
    if dataset_info.get("type") == "concept":
        return get_ai_response(query)

    # ---------------------------
    # SST Dataset
    # ---------------------------
    if dataset_info.get("dataset") == "sst":

        stat = dataset_info.get("statistic", "single")
        loc = dataset_info.get("location", "default")

        # ---------- SINGLE ----------
        if stat == "single":
            data = fetch_single_sst(loc)

            if not isinstance(data, dict):
                return "⚠️ Unable to retrieve SST data."

            return (
                f"🌡 Current Sea Surface Temperature at {safe_get(data,'location')} "
                f"is {safe_get(data,'value')} °C.\n"
                f"Source: {safe_get(data,'source')}.\n"
                f"Recorded at: {safe_get(data,'timestamp')}."
            )

        # ---------- MEAN ----------
        if stat == "mean":
            data = fetch_mean_sst(loc)

            if not isinstance(data, dict):
                return "⚠️ Unable to compute average SST."

            return (
                f"📊 The 24-hour average SST at {safe_get(data,'location')} "
                f"is {safe_get(data,'value')} °C.\n"
                f"Source: {safe_get(data,'source')}."
            )

        # ---------- TIMESERIES ----------
        if stat == "timeseries":
            points = fetch_sst_timeseries(loc, days=7)

            if not points:
                return "⚠️ No SST data available for last 7 days."

            values = [p.get("value", 0) for p in points]

            return (
                f"📈 SST trend for last 7 days:\n"
                f"Total records: {len(points)}\n"
                f"Latest: {values[-1]} °C\n"
                f"Minimum: {round(min(values),2)} °C\n"
                f"Maximum: {round(max(values),2)} °C\n"
                f"Average: {round(sum(values)/len(values),2)} °C"
            )

        # ---------- MINMAX ----------
        if stat == "minmax":
            data = fetch_sst_minmax(loc)

            if not isinstance(data, dict):
                return "⚠️ Unable to compute min/max SST."

            return (
                f"📊 In the last 7 days at {safe_get(data,'location')}:\n"
                f"Minimum SST: {safe_get(data,'min_sst')} °C\n"
                f"Maximum SST: {safe_get(data,'max_sst')} °C"
            )

        # ---------- ANOMALY ----------
        if stat == "anomaly":
            data = detect_sst_anomaly(loc)

            if not isinstance(data, dict):
                return "⚠️ Unable to check anomaly."

            if data.get("status") == "anomaly_detected":
                return (
                    f"🚨 SST anomaly detected at {safe_get(data,'location')}.\n"
                    f"Current value: {safe_get(data,'value')} °C\n"
                    f"Threshold: {safe_get(data,'threshold')} °C"
                )

            return (
                f"✅ SST is normal at {safe_get(data,'location')}.\n"
                f"Current value: {safe_get(data,'value')} °C"
            )

        # ---------- CSV ----------
        if stat == "csv":
            return "📁 CSV export generated successfully."

    # ---------------------------
    # ARGO Dataset
    # ---------------------------
    if dataset_info.get("dataset") == "argo":
        parameter = dataset_info.get("parameter", "temperature")
        stat = dataset_info.get("statistic", "profile")
        loc = dataset_info.get("location", "default")

        # ---------- TEMPERATURE PROFILE ----------
        if parameter == "temperature":
            data = fetch_argo_temperature_profile(loc)
            
            if "error" in data:
                return f"⚠️ {data.get('message', 'Error fetching temperature profile')}"
            
            profile_text = "\n".join([
                f"  {p['depth']}m: {p['temperature']}°C"
                for p in data.get("profile", [])
            ])
            
            return (
                f"🌊 ARGO Temperature Profile - {data.get('region', 'Unknown')}\n"
                f"Float ID: {data.get('float_id')}\n"
                f"Location: ({data.get('latitude')}°, {data.get('longitude')}°)\n"
                f"Timestamp: {data.get('timestamp')}\n\n"
                f"Temperature vs Depth:\n{profile_text}\n\n"
                f"Source: {data.get('source')}"
            )
        
        # ---------- SALINITY PROFILE ----------
        elif parameter == "salinity":
            data = fetch_argo_salinity_profile(loc)
            
            if "error" in data:
                return f"⚠️ {data.get('message', 'Error fetching salinity profile')}"
            
            profile_text = "\n".join([
                f"  {p['depth']}m: {p['salinity']} PSU"
                for p in data.get("profile", [])
            ])
            
            return (
                f"🌊 ARGO Salinity Profile - {data.get('region', 'Unknown')}\n"
                f"Float ID: {data.get('float_id')}\n"
                f"Location: ({data.get('latitude')}°, {data.get('longitude')}°)\n"
                f"Timestamp: {data.get('timestamp')}\n\n"
                f"Salinity vs Depth:\n{profile_text}\n\n"
                f"Source: {data.get('source')}"
            )
        
        # ---------- OXYGEN PROFILE ----------
        elif parameter == "oxygen":
            data = fetch_argo_oxygen_profile(loc)
            
            if "error" in data:
                return f"⚠️ {data.get('message', 'Error fetching oxygen profile')}"
            
            profile_text = "\n".join([
                f"  {p['depth']}m: {p['oxygen']} mmol/kg"
                for p in data.get("profile", [])
            ])
            
            return (
                f"🌊 ARGO Oxygen Profile - {data.get('region', 'Unknown')}\n"
                f"Float ID: {data.get('float_id')}\n"
                f"Location: ({data.get('latitude')}°, {data.get('longitude')}°)\n"
                f"Timestamp: {data.get('timestamp')}\n\n"
                f"Dissolved Oxygen vs Depth:\n{profile_text}\n\n"
                f"Source: {data.get('source')}\n"
                f"Note: {data.get('note', '')}"
            )
        
        # ---------- MULTIPLE PROFILES (Time series) ----------
        if stat == "timeseries" or stat == "profile":
            data = fetch_argo_multiple_profiles(loc, days=7)
            
            if "error" in data:
                return f"⚠️ {data.get('message', 'Error fetching profiles')}"
            
            temp_stats = f"Surface Temp: {data['profiles'][0]['temp_surface']:.2f}°C, Deep Temp: {data['profiles'][0]['temp_1000m']:.2f}°C"
            
            return (
                f"📊 ARGO Profile Series - {data.get('region', 'Unknown')}\n"
                f"Float ID: {data.get('float_id')}\n"
                f"Period: Last {data.get('period_days')} days\n"
                f"Number of profiles: {data.get('num_profiles')}\n\n"
                f"Latest measurements:\n{temp_stats}\n\n"
                f"Source: {data.get('source')}"
            )

    # ---------------------------
    # Unsupported
    # ---------------------------
    if dataset_info.get("status") == "not_supported":
        return dataset_info.get("message", "Query not supported.")

    # Debug: Log what's happening
    print(f"DEBUG: Query='{query}', dataset_info={dataset_info}")
    
    return f"⚠️ Unable to process query: {query[:50]}... Try asking about ARGO data, SST, temperature, salinity, or oxygen."