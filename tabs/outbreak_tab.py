from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List
from tabs.outbreak_summary import summarize_outbreak_json

import gradio as gr

from core.config import LOCATION_FILE, OUTBREAK_FILE
from core.utils import now_iso


# =========================================================
# Keyword pack (Spain bilingual)
# =========================================================
SPAIN_KEYWORDS = [
    "cough", "tos",
    "fever", "fiebre",
    "sore throat", "dolor de garganta",
    "shortness of breath", "falta de aire",
    "diarrhea", "diarrea",
    "vomiting", "vómitos",
    "flu", "gripe",
    "covid", "covid sintomas",
]


# =========================================================
# Helpers
# =========================================================
def _location_to_geo(location: str) -> str:
    loc = (location or "").lower()

    if "spain" in loc or "barcelona" in loc or "madrid" in loc:
        return "ES"
    if "yemen" in loc or "sana" in loc:
        return "YE"
    if "usa" in loc or "united states" in loc:
        return "US"
    if "uk" in loc or "united kingdom" in loc:
        return "GB"
    if "france" in loc:
        return "FR"
    if "germany" in loc:
        return "DE"

    return ""  # worldwide


def _chunk_list(items: List[str], n: int) -> List[List[str]]:
    return [items[i:i + n] for i in range(0, len(items), n)]


# =========================================================
# Google Trends Fetch (Working stable logic)
# =========================================================
def fetch_symptom_trends_geo(geo: str) -> Dict[str, Any]:
    """
    Fetch symptom trends using pytrends (stable version).
    Uses timeframe "today 3-m" and keyword chunking.
    """
    try:
        from pytrends.request import TrendReq  # type: ignore
        import pandas as pd  # type: ignore
    except Exception as e:
        return {"error": f"Missing dependencies (pytrends/pandas): {e}"}

    pytrends = TrendReq(hl="en-US", tz=0)

    # If Spain, use bilingual keywords
    if geo == "ES":
        keywords = SPAIN_KEYWORDS
    else:
        # Generic English keywords for other geos
        keywords = [
            "cough", "fever", "sore throat", "shortness of breath",
            "diarrhea", "vomiting", "flu", "covid symptoms",
            "headache", "fatigue"
        ]

    chunks = _chunk_list(keywords, 5)
    all_results = []

    for chunk in chunks:
        try:
            pytrends.build_payload(
                chunk,
                cat=0,
                timeframe="today 3-m",
                geo=geo,
                gprop=""
            )

            df = pytrends.interest_over_time()
            if df is None or df.empty:
                continue

            if "isPartial" in df.columns:
                df = df.drop(columns=["isPartial"])

            all_results.append(df)

        except Exception as e:
            # continue with next chunk
            print(f"[outbreak_tab] ⚠️ chunk fetch failed: {chunk} error={e}")
            continue

    if not all_results:
        return {"error": "No data returned from Google Trends (blocked or rate-limited)."}

    merged = pd.concat(all_results, axis=1)

    # recent 7 days average vs baseline (14 days from previous 21-day window)
    recent = merged.tail(7).mean()
    baseline = merged.tail(21).head(14).mean()

    spike_ratio = (recent + 1) / (baseline + 1)
    spike_ratio = spike_ratio.sort_values(ascending=False)

    top_signals = []
    for k, v in spike_ratio.items():
        top_signals.append({
            "keyword": str(k),
            "spike_ratio": round(float(v), 2),
            "recent_avg": round(float(recent[k]), 2),
            "baseline_avg": round(float(baseline[k]), 2)
        })

    preview_df = merged.tail(10).copy()
    preview_df.index = preview_df.index.astype(str)

    return {
        "ts": datetime.now(timezone.utc).isoformat(),
        "geo": geo,
        "timeframe": "today 3-m",
        "top_spiking_keywords": top_signals[:10],
        "raw_dataframe_preview": preview_df.to_dict()
    }


def summarize_outbreak_context(trend_data: Dict[str, Any], location: str) -> Dict[str, Any]:
    ts = now_iso()

    if not trend_data:
        return {"ts": ts, "location": location, "error": "No trend data returned."}

    if trend_data.get("error"):
        return {
            "ts": ts,
            "location": location,
            "risk_level": "unknown",
            "signals": [],
            "advice": ["Could not fetch trends data. Try again later."],
            "error": trend_data.get("error"),
        }

    signals = trend_data.get("top_spiking_keywords") or []
    if not signals:
        return {
            "ts": ts,
            "location": location,
            "risk_level": "low",
            "signals": [],
            "advice": ["No significant trend spikes detected."],
        }

    # Determine risk level based on top spike ratio
    top = signals[0]
    spike = float(top.get("spike_ratio", 0) or 0)

    if spike >= 2.8:
        risk_level = "high"
    elif spike >= 1.8:
        risk_level = "moderate"
    else:
        risk_level = "low"

    advice = [
        "This is NOT outbreak confirmation.",
        "Google Trends reflects search interest, which may reflect illness activity, media attention, or seasonal patterns.",
        "Compare with your daily check-in symptom logs.",
        "If the spike persists 3–7 days, treat as a stronger weak-signal indicator.",
    ]

    return {
        "ts": ts,
        "location": location,
        "geo": trend_data.get("geo"),
        "timeframe": trend_data.get("timeframe"),
        "risk_level": risk_level,
        "signals": signals,
        "advice": advice,
        "preview": trend_data.get("raw_dataframe_preview", {}),
        "source": "pytrends",
    }


def compare_symptoms_to_outbreak(symptoms: List[str], outbreak_obj: Dict[str, Any]) -> str:
    if not outbreak_obj or not isinstance(outbreak_obj, dict):
        return "No outbreak context cached yet. Click **Fetch outbreak context** first."

    risk_level = outbreak_obj.get("risk_level", "unknown")
    signals = outbreak_obj.get("signals", [])

    keywords = []
    if isinstance(signals, list):
        for s in signals:
            if isinstance(s, dict) and s.get("keyword"):
                keywords.append(str(s.get("keyword")))

    symptoms_norm = [s.lower().strip() for s in (symptoms or [])]
    keywords_norm = [k.lower().strip() for k in keywords]

    matches = []
    for s in symptoms_norm:
        if any(s in k or k in s for k in keywords_norm):
            matches.append(s)

    md = []
    md.append("### Outbreak context match (Google Trends weak-signal)")
    md.append(f"- **Community risk level:** **{risk_level}**")
    md.append(f"- **Location:** {outbreak_obj.get('location', 'unknown')}")

    if keywords:
        md.append("\n### Top rising keywords")
        for k in keywords[:7]:
            md.append(f"- {k}")

    if symptoms_norm:
        md.append("\n### Your selected symptoms")
        md.append(", ".join(symptoms_norm))

    if matches:
        md.append(f"\n✅ **Overlap detected**: {', '.join(sorted(set(matches)))}")
        md.append("\nThis does not confirm infection; it is only a weak-signal correlation.")
    else:
        md.append("\nNo clear overlap with trending keywords (simple check).")

    advice = outbreak_obj.get("advice") or []
    if advice:
        md.append("\n### Safe public advice")
        for a in advice[:6]:
            md.append(f"- {a}")

    return "\n".join(md)


# =========================================================
# Tab UI
# =========================================================
def build(store, llm=None):
    gr.Markdown("## Outbreak Context (Google Trends Weak-Signal Radar)")
    gr.Markdown(
        "This module fetches Google Trends symptom-related searches for the selected geo. "
        "It is a proxy weak-signal indicator, not outbreak confirmation."
    )

    saved_loc = store.load_json(LOCATION_FILE, {})
    default_location = saved_loc.get("location", "Barcelona, Spain")

    location_display = gr.Textbox(
        label="Saved location (from Settings)",
        value=default_location,
        interactive=False,
    )

    refresh_location_btn = gr.Button("Refresh saved location", variant="secondary")

    fetch_btn = gr.Button("Fetch outbreak context (Google Trends)", variant="primary")
    outbreak_json = gr.JSON(label="Outbreak context (cached)")

    # ✅ NEW summarize UI
    summarize_btn = gr.Button("📝 Summarize outbreak context", variant="secondary")
    summary_md = gr.Markdown()

    user_symptoms = gr.CheckboxGroup(
        choices=[
            "cough", "fever", "sore throat", "shortness of breath",
            "diarrhea", "vomiting", "headache", "fatigue", "body aches",
        ],
        label="Select symptoms you're currently experiencing",
    )

    compare_btn = gr.Button("Compare with outbreak context", variant="secondary")
    match_md = gr.Markdown()

    def refresh_location_handler():
        saved_loc = store.load_json(LOCATION_FILE, {})
        return saved_loc.get("location", "Barcelona, Spain")

    def fetch_outbreak_handler():
        saved_loc = store.load_json(LOCATION_FILE, {})
        location = saved_loc.get("location", "Barcelona, Spain")
        geo = _location_to_geo(location) or "ES"

        trend_data = fetch_symptom_trends_geo(geo)
        outbreak_obj = summarize_outbreak_context(trend_data, location)

        store.save_json(OUTBREAK_FILE, outbreak_obj)
        return outbreak_obj

    def load_cached_outbreak():
        return store.load_json(OUTBREAK_FILE, {})

    def compare_outbreak_handler(user_symptoms: List[str]):
        outbreak_obj = store.load_json(OUTBREAK_FILE, {})
        return compare_symptoms_to_outbreak(user_symptoms or [], outbreak_obj)

    # ✅ NEW summarize handler
    def summarize_handler(outbreak_obj: dict):
        return summarize_outbreak_json(outbreak_obj)

    refresh_location_btn.click(fn=refresh_location_handler, inputs=[], outputs=[location_display])

    fetch_btn.click(fn=fetch_outbreak_handler, inputs=[], outputs=[outbreak_json])

    # ✅ NEW summarize wiring
    summarize_btn.click(fn=summarize_handler, inputs=[outbreak_json], outputs=[summary_md])

    compare_btn.click(fn=compare_outbreak_handler, inputs=[user_symptoms], outputs=[match_md])

    return {
        "on_load": [
            (refresh_location_handler, [], [location_display]),
            (load_cached_outbreak, [], [outbreak_json]),
        ]
    }
