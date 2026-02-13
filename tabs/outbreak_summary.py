from __future__ import annotations

from typing import Any, Dict, List


def summarize_outbreak_json(outbreak_obj: Dict[str, Any]) -> str:
    """
    Takes the cached outbreak context JSON and returns a short readable Markdown summary.
    Safe: does NOT claim outbreak confirmation.
    """

    if not outbreak_obj or not isinstance(outbreak_obj, dict):
        return "⚠️ No outbreak context found. Please click **Fetch outbreak context** first."

    if outbreak_obj.get("error"):
        return f"⚠️ Could not fetch outbreak context:\n\n- **Error:** {outbreak_obj.get('error')}"

    location = outbreak_obj.get("location", "Unknown location")
    geo = outbreak_obj.get("geo", "Unknown geo")
    timeframe = outbreak_obj.get("timeframe", "Unknown timeframe")
    risk_level = outbreak_obj.get("risk_level", "unknown")

    signals = outbreak_obj.get("signals") or []
    advice = outbreak_obj.get("advice") or []

    # Extract top signals
    top_lines: List[str] = []
    if isinstance(signals, list):
        for s in signals[:5]:
            if isinstance(s, dict):
                kw = s.get("keyword", "unknown")
                spike = s.get("spike_ratio", "n/a")
                recent = s.get("recent_avg", "n/a")
                base = s.get("baseline_avg", "n/a")
                top_lines.append(f"- **{kw}** → spike **{spike}x** (recent={recent}, baseline={base})")
            elif isinstance(s, str):
                top_lines.append(f"- {s}")

    md = []
    md.append("## 🦠 Outbreak Weak-Signal Summary (Google Trends)")
    md.append(f"- **Location:** {location}")
    md.append(f"- **Geo scope:** {geo}")
    md.append(f"- **Timeframe:** {timeframe}")
    md.append(f"- **Risk level:** **{risk_level.upper()}**")
    md.append("")
    md.append("### 🔥 Top rising symptom keywords")
    if top_lines:
        md.extend(top_lines)
    else:
        md.append("- No strong spikes detected.")

    md.append("")
    md.append("### 📝 Interpretation (safe)")
    md.append(
        "This does **not** confirm an outbreak. It only indicates increased public search interest, "
        "which may reflect seasonal illness patterns, local spread, or media attention."
    )

    if advice:
        md.append("")
        md.append("### ✅ Suggested next steps")
        for a in advice[:4]:
            md.append(f"- {a}")

    return "\n".join(md)
