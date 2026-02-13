from __future__ import annotations

from typing import Any, Dict, List

from .config import DOMAINS
from .utils import clamp01, ensure_list, last_n, safe_mean, now_iso


def normalize_daily_entry(entry: Dict[str, Any]) -> Dict[str, Any]:
    """
    Convert raw user input into normalized features.
    Keep this simple for MVP; expand later with NLP extraction.
    """
    fatigue = float(entry.get("fatigue", 0) or 0)
    stress = float(entry.get("stress", 0) or 0)
    breath = float(entry.get("breathlessness", 0) or 0)
    sleep = float(entry.get("sleep_hours", 0) or 0)
    steps = float(entry.get("steps", 0) or 0)
    appetite = float(entry.get("appetite_change", 0) or 0)  # -2..+2
    notes = (entry.get("notes") or "").strip()

    feat = {
        "ts": entry.get("ts") or now_iso(),
        "fatigue_n": clamp01(fatigue / 10.0),
        "stress_n": clamp01(stress / 10.0),
        "breath_n": clamp01(breath / 10.0),
        "sleep_deficit_n": clamp01(max(0.0, (7.0 - sleep)) / 4.0),      # assumes 7h target
        "low_activity_n": clamp01(max(0.0, (6000.0 - steps)) / 6000.0), # assumes 6k steps target
        "appetite_shift_n": clamp01(abs(appetite) / 2.0),
        "notes": notes,
    }
    return feat


def compute_risk_scores(normalized: List[Dict[str, Any]]) -> Dict[str, float]:
    """
    MVP heuristic risk scoring (0..100). Replace with ML later.
    Uses last 7 days of normalized signals.
    """
    recent = last_n(normalized, 7)

    fatigue = safe_mean([x.get("fatigue_n", 0) for x in recent]) or 0.0
    stress = safe_mean([x.get("stress_n", 0) for x in recent]) or 0.0
    breath = safe_mean([x.get("breath_n", 0) for x in recent]) or 0.0
    sleep_def = safe_mean([x.get("sleep_deficit_n", 0) for x in recent]) or 0.0
    low_act = safe_mean([x.get("low_activity_n", 0) for x in recent]) or 0.0
    appetite = safe_mean([x.get("appetite_shift_n", 0) for x in recent]) or 0.0

    cardiac = 100.0 * clamp01(0.30*stress + 0.25*sleep_def + 0.25*fatigue + 0.20*low_act)
    respiratory = 100.0 * clamp01(0.55*breath + 0.25*fatigue + 0.20*sleep_def)
    metabolic = 100.0 * clamp01(0.35*low_act + 0.25*sleep_def + 0.25*appetite + 0.15*fatigue)

    return {"cardiac": cardiac, "respiratory": respiratory, "metabolic": metabolic}


def risk_level(score: float) -> str:
    if score < 30:
        return "low"
    if score < 60:
        return "moderate"
    return "high"


def compute_trend_vs_baseline(baseline: Dict[str, Any], recent_scores: Dict[str, float]) -> Dict[str, Any]:
    """
    Baseline comparison (simple MVP).
    Baseline may later include typical risk scores once enough data is collected.
    """
    base_scores = baseline.get("baseline_risk_scores") or {}
    out: Dict[str, Any] = {}
    for d in DOMAINS:
        b = base_scores.get(d)
        r = recent_scores.get(d)
        if isinstance(b, (int, float)) and isinstance(r, (int, float)) and b > 0:
            out[d] = {"baseline": float(b), "recent": float(r), "delta_pct": 100.0*(r-b)/b}
        else:
            out[d] = {"baseline": b, "recent": r, "delta_pct": None}
    return out


def compute_env_symptom_hint(daily_norm: List[Dict[str, Any]], env: List[Dict[str, Any]]) -> str:
    """
    MVP hint: if both exist, mention a potential link.
    Replace with proper correlation tests later.
    """
    recent_daily = last_n(daily_norm, 7)
    recent_env = last_n(ensure_list(env), 7)

    aqi_vals: List[float] = []
    breath_vals: List[float] = []
    for d, e in zip(recent_daily, recent_env):
        aqi = e.get("aqi")
        breath = d.get("breath_n")
        if isinstance(aqi, (int, float)) and isinstance(breath, (int, float)):
            aqi_vals.append(float(aqi))
            breath_vals.append(float(breath))

    if len(aqi_vals) >= 3:
        median_aqi = sorted(aqi_vals)[len(aqi_vals)//2]
        high = [b for a, b in zip(aqi_vals, breath_vals) if a >= median_aqi]
        low = [b for a, b in zip(aqi_vals, breath_vals) if a < median_aqi]
        if high and low and (safe_mean(high) or 0) > (safe_mean(low) or 0) + 0.10:
            return "Hint: breathing discomfort appears higher on higher AQI days (MVP heuristic)."
    return "No clear environment-symptom hint yet (need more data or AQI values)."


import requests
from datetime import datetime, timezone


def fetch_environment(location: str) -> dict:
    location = (location or "").strip()
    if not location:
        location = "Barcelona, Spain"

    ts = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

    # ----------------------------
    # 1) Geocoding
    # ----------------------------
    geo_url = "https://geocoding-api.open-meteo.com/v1/search"
    geo_params = {"name": location, "count": 1, "language": "en", "format": "json"}

    r = requests.get(geo_url, params=geo_params, timeout=20)
    data = r.json()

    results = data.get("results") or []
    if not results:
        return {
            "ts": ts,
            "location": location,
            "error": "Location not found in Open-Meteo geocoding API",
        }

    loc = results[0]
    lat = loc.get("latitude")
    lon = loc.get("longitude")
    resolved_name = f"{loc.get('name')}, {loc.get('country')}"

    # ----------------------------
    # 2) Weather fetch
    # ----------------------------
    weather_url = "https://api.open-meteo.com/v1/forecast"
    weather_params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m",
        "timezone": "auto",
    }

    rw = requests.get(weather_url, params=weather_params, timeout=20)
    wdata = rw.json()

    current_weather = wdata.get("current") or {}
    temp_c = current_weather.get("temperature_2m")
    humidity_pct = current_weather.get("relative_humidity_2m")

    # ----------------------------
    # 3) Air quality fetch
    # ----------------------------
    air_url = "https://air-quality-api.open-meteo.com/v1/air-quality"
    air_params = {
        "latitude": lat,
        "longitude": lon,
        "current": "pm10,pm2_5",
        "timezone": "auto",
    }

    ra = requests.get(air_url, params=air_params, timeout=20)
    adata = ra.json()

    current_air = adata.get("current") or {}
    pm25 = current_air.get("pm2_5")
    pm10 = current_air.get("pm10")

    # AQI is not directly returned in Open-Meteo free API
    aqi = None

    return {
        "ts": ts,
        "location": resolved_name,
        "latitude": lat,
        "longitude": lon,
        "temp_c": temp_c,
        "humidity_pct": humidity_pct,
        "aqi": aqi,
        "pm25": pm25,
        "pm10": pm10,
        "notes": "Fetched from Open-Meteo weather + air quality API",
    }



def fetch_outbreak_context_stub(region: str) -> Dict[str, Any]:
    """
    Placeholder for trusted feeds (WHO, CDC/ECDC, ProMED, etc.).
    For hackathon: store a simple 'current trend' object.
    """
    return {
        "ts": now_iso(),
        "region": region or "global",
        "headline": "stub: no live feed connected",
        "signals": []
    }
