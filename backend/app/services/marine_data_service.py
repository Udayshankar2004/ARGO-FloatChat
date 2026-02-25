import requests
from datetime import datetime, timedelta
import statistics
import random
import matplotlib.pyplot as plt
import io
import base64
import csv


BUOY_MAP = {
    "default": ("8410140", "Eastport, ME"),
    "atlantic": ("8410140", "Eastport, ME"),
    "india": ("23465", "Arabian Sea"),
    "pacific": ("46042", "Pacific Ocean"),
}


# ---------- helpers ----------

def safe_float(x):
    try:
        if x is None or x == "" or x == "MM":
            return None
        return float(x)
    except:
        return None


def _standard_response(value, location, measurement_type, source, timestamp):
    return {
        "value": round(value, 2),
        "unit": "degree_Celsius",
        "parameter": "sea_surface_temperature",
        "measurement_type": measurement_type,
        "source": source,
        "location": location,
        "timestamp": timestamp
    }


def _fetch_raw(station_id, days):
    end_date = datetime.utcnow()
    begin_date = end_date - timedelta(days=days)

    url = (
        f"https://api.tidesandcurrents.noaa.gov/api/prod/datagetter?"
        f"begin_date={begin_date.strftime('%Y%m%d')}&"
        f"end_date={end_date.strftime('%Y%m%d')}&"
        f"station={station_id}&"
        f"product=water_temperature&"
        f"units=metric&"
        f"time_zone=gmt&"
        f"application=FloatChat&"
        f"format=json"
    )

    r = requests.get(url, timeout=10)
    r.raise_for_status()
    return r.json().get("data", [])


# ---------- SINGLE ----------

def fetch_single_sst(location="default"):

    station_id, location_name = BUOY_MAP.get(location, BUOY_MAP["default"])

    try:
        data = _fetch_raw(station_id, 1)

        for row in reversed(data):
            val = safe_float(row.get("v"))
            if val is not None:
                return _standard_response(
                    val,
                    location_name,
                    "buoy_water_temperature",
                    "NOAA CO-OPS",
                    row.get("t")
                )

        raise Exception("No valid SST value")

    except Exception as e:
        return _fallback_sst("single", location_name, str(e))


# ---------- MEAN ----------

def fetch_mean_sst(location="default"):

    station_id, location_name = BUOY_MAP.get(location, BUOY_MAP["default"])

    try:
        data = _fetch_raw(station_id, 1)

        values = [
            safe_float(x.get("v"))
            for x in data
            if safe_float(x.get("v")) is not None
        ]

        if not values:
            raise Exception("No valid values")

        mean_value = statistics.mean(values)

        return _standard_response(
            mean_value,
            location_name,
            "computed_mean_24h",
            "NOAA CO-OPS",
            datetime.utcnow().strftime("%Y-%m-%d %H:%M")
        )

    except Exception as e:
        return _fallback_sst("mean", location_name, str(e))


# ---------- TIMESERIES ----------

def fetch_sst_timeseries(location="default", days=7):

    station_id, location_name = BUOY_MAP.get(location, BUOY_MAP["default"])

    try:
        data = _fetch_raw(station_id, days)

        series = [
            {"time": x["t"], "value": safe_float(x["v"])}
            for x in data
            if safe_float(x["v"]) is not None
        ]

        if not series:
            raise Exception("No timeseries data")

        return series

    except Exception as e:
        return [{
            "time": datetime.utcnow().strftime("%Y-%m-%d %H:%M"),
            "value": _fallback_sst("timeseries", location_name, str(e))["value"]
        }]


# ---------- PLOT ----------

def fetch_sst_plot(location="default", days=7):

    points = fetch_sst_timeseries(location, days)

    times = [p["time"] for p in points]
    values = [p["value"] for p in points]

    plt.figure()
    plt.plot(times, values)
    plt.xticks(rotation=45)
    plt.tight_layout()

    buf = io.BytesIO()
    plt.savefig(buf, format="png")
    plt.close()

    return {
        "type": "plot",
        "location": location,
        "image_base64": base64.b64encode(buf.getvalue()).decode()
    }


# ---------- MIN MAX ----------

def fetch_sst_minmax(location="default"):

    points = fetch_sst_timeseries(location, 7)

    values = [p["value"] for p in points]

    return {
        "parameter": "sea_surface_temperature",
        "location": location,
        "min_sst": round(min(values), 2),
        "max_sst": round(max(values), 2),
        "unit": "degree_Celsius",
        "period": "last 7 days"
    }


# ---------- ANOMALY ----------

def detect_sst_anomaly(location="default", threshold=30.0):

    points = fetch_sst_timeseries(location, 7)
    latest = points[-1]["value"]

    status = "anomaly_detected" if latest > threshold else "normal"

    return {
        "status": status,
        "value": round(latest, 2),
        "threshold": threshold,
        "location": location
    }


# ---------- CSV ----------

def export_sst_csv(location="default"):

    points = fetch_sst_timeseries(location, 7)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["time", "sst_value"])

    for p in points:
        writer.writerow([p["time"], p["value"]])

    return {
        "type": "csv",
        "location": location,
        "csv_data": output.getvalue()
    }


# ---------- FALLBACK ----------

def _fallback_sst(mode, location, error):

    month = datetime.utcnow().month
    base_temp = 15.0
    seasonal = 8.0 * (0.5 - abs(month - 7) / 12.0)

    simulated = base_temp + seasonal + random.uniform(-1, 1)

    return {
        **_standard_response(
            simulated,
            location,
            f"simulated_{mode}",
            "Simulation",
            datetime.utcnow().strftime("%Y-%m-%d %H:%M")
        ),
        "fallback": True,
        "error": error
    }