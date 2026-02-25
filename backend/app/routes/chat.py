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
    export_sst_csv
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

        # ---- memory context ----
        if request.session_id:
            mem = get_memory(request.session_id)
            context = " ".join([m["query"] for m in mem])
            clean_query = f"{context} {clean_query}".strip()

        answer = process_query(clean_query)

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

    if request.session_id:
        mem = get_memory(request.session_id)
        context = " ".join([m["query"] for m in mem])
        clean_query = f"{context} {clean_query}".strip()

    answer = process_query(clean_query)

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

def process_query(query):

    analysis = analyze_query(query)

    if analysis.get("type") == "non-marine":
        return analysis.get("message", "Query not related to marine data.")

    dataset_info = resolve_dataset(query)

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
    # Unsupported
    # ---------------------------
    if dataset_info.get("status") == "not_supported":
        return dataset_info.get("message", "Query not supported.")

    return "Unable to process the query."