from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional

import gradio as gr

from core.config import BASELINE_FILE, DAILY_FILE, ENV_FILE
from core.utils import ensure_list, last_n, now_iso


# =========================================================
# 🔧 Clean payload (avoid saving empty/zero placeholders)
# =========================================================
def _clean_optional_payload(payload: dict) -> dict:
    cleaned = {}
    for k, v in payload.items():
        if v is None:
            continue

        if isinstance(v, str):
            if v.strip() == "":
                continue
            cleaned[k] = v.strip()
            continue

        if isinstance(v, (int, float)):
            if v == 0:
                continue
            cleaned[k] = v
            continue

        if isinstance(v, list):
            if len(v) == 0:
                continue
            cleaned[k] = v
            continue

        cleaned[k] = v

    return cleaned


# =========================================================
# 🚨 Red flag detection (code-based safety override)
# =========================================================
RED_FLAG_PATTERNS = [
    r"\bchest pain\b",
    r"\bcan't breathe\b",
    r"\bdifficulty breathing\b",
    r"\bfaint(ed|ing)?\b",
    r"\bconfusion\b",
    r"\bsevere headache\b",
    r"\bweakness on one side\b",
    r"\bslurred speech\b",
    r"\bblood in stool\b",
    r"\bblood in vomit\b",
    r"\bsuicidal\b",
    r"\bkill myself\b",
]


def _scan_red_flags(text: str) -> List[str]:
    if not text:
        return []
    t = text.lower()
    flags = []
    for rx in RED_FLAG_PATTERNS:
        if re.search(rx, t):
            flags.append(rx)
    return flags


# =========================================================
# 🎙️ Voice → text (placeholder architecture)
# =========================================================
def _transcribe_voice(llm: Any, voice_path: Optional[str]) -> str:
    """
    Placeholder transcription design.
    In production: use Whisper / Gemini STT / Azure STT.
    """
    if not voice_path:
        return ""

    if not llm:
        return ""

    prompt = f"""
You are a speech-to-text assistant.

A user provided a voice note file path:
{voice_path}

You do NOT have access to the audio in this environment.
Return ONLY this placeholder transcription:
"[Voice note received: transcription requires speech model]"
"""

    try:
        if hasattr(llm, "generate") and callable(llm.generate):
            return str(llm.generate(prompt)).strip()
        if hasattr(llm, "complete") and callable(llm.complete):
            return str(llm.complete(prompt)).strip()
        if callable(llm):
            return str(llm(prompt)).strip()
    except Exception as e:
        print(f"[daily_checkin] ⚠️ voice transcription failed: {e}")

    return ""


# =========================================================
# 🧠 Risk level mapping (code-based, stable)
# =========================================================
def _risk_level(score_0_100: float) -> str:
    s = float(score_0_100 or 0.0)
    if s >= 80:
        return "CRITICAL"
    if s >= 60:
        return "HIGH"
    if s >= 40:
        return "MODERATE"
    return "LOW"


# =========================================================
# 🧠 Trend logic (simple math)
# =========================================================
def _compute_trend(history: List[dict], domain: str, window: int = 7) -> str:
    """
    Uses saved LLM scores if available.
    Returns: improving / stable / worsening / n/a
    """
    if not history:
        return "n/a"

    recent = history[-window:]
    vals = []
    for r in recent:
        scores = r.get("computed_scores", {}) or {}
        v = scores.get(domain, None)
        if isinstance(v, (int, float)):
            vals.append(float(v))

    if len(vals) < 3:
        return "n/a"

    # compare average of first half vs second half
    mid = len(vals) // 2
    first_avg = sum(vals[:mid]) / max(1, len(vals[:mid]))
    second_avg = sum(vals[mid:]) / max(1, len(vals[mid:]))

    delta = second_avg - first_avg
    if delta > 7:
        return "worsening"
    if delta < -7:
        return "improving"
    return "stable"


# =========================================================
# 🧠 LLM-based scoring engine
# =========================================================
DOMAIN_SCHEMA = [
    "Respiratory / Infection-like",
    "Hydration / Heat stress",
    "GI / Food-related",
    "Stress / Overload",
    "Lifestyle imbalance",
    "MSK strain",
    "Eye strain",
    "General wellbeing",
]


def _llm_score_daily(llm: Any, payload: dict) -> dict:
    """
    Model returns structured JSON:
    {
      "domain_scores": {"Respiratory / Infection-like": 0-100, ...},
      "primary_signal": "...",
      "secondary_signal": "...",
      "confidence": "low|medium|high",
      "reasoning": "...short explanation...",
      "actions": ["...", "..."],
      "watchouts": ["...", "..."]
    }
    """
    if not llm:
        return {}

    prompt = f"""
You are a weak health-signal scoring engine.

Task:
Analyze daily self-reported inputs (NOT medical records) and detect early weak signals.
Do NOT diagnose. Do NOT label cardiac disease, cancer, stroke, etc.
Use ONLY the allowed domain list.

Allowed domains:
{json.dumps(DOMAIN_SCHEMA, ensure_ascii=False)}

INPUT JSON:
{json.dumps(payload, ensure_ascii=False, indent=2)}

Rules:
- Return ONLY valid JSON.
- domain_scores must include ALL allowed domains (0 to 100).
- Scores reflect "signal strength", not diagnosis.
- Use conservative scoring: mild symptoms should not produce high scores unless pattern is clear.
- If only stress/work exposure is present, prefer "Stress / Overload" or "Lifestyle imbalance".
- If cough + dust exposure -> Respiratory / Infection-like should increase.
- Calf pain after activity -> MSK strain signal.
- If hydration slider low or "low water intake" exposure -> Hydration / Heat stress increases.

Return JSON format:
{{
  "domain_scores": {{
    "Respiratory / Infection-like": 0,
    "Hydration / Heat stress": 0,
    "GI / Food-related": 0,
    "Stress / Overload": 0,
    "Lifestyle imbalance": 0,
    "MSK strain": 0,
    "Eye strain": 0,
    "General wellbeing": 0
  }},
  "primary_signal": "...",
  "secondary_signal": "...",
  "confidence": "low|medium|high",
  "reasoning": "short explanation (2-4 lines max)",
  "actions": ["...", "...", "..."],
  "watchouts": ["...", "..."]
}}
"""

    try:
        if hasattr(llm, "generate") and callable(llm.generate):
            raw = llm.generate(prompt)
        elif hasattr(llm, "complete") and callable(llm.complete):
            raw = llm.complete(prompt)
        elif callable(llm):
            raw = llm(prompt)
            print("\n[daily_checkin] RAW MODEL TEXT:\n", raw, "\n")
        else:
            return {}

        if isinstance(raw, dict):
            return raw

        raw = str(raw).strip()

        if raw.startswith("{") and raw.endswith("}"):
            return json.loads(raw)

        m = re.search(r"\{.*\}", raw, flags=re.DOTALL)
        if m:
            return json.loads(m.group(0))

    except Exception as e:
        print(f"[daily_checkin] ⚠️ LLM scoring failed: {e}")

    return {}


def _safe_domain_scores(d: dict) -> dict:
    """
    Ensure all domains exist and clamp 0-100.
    """
    scores = {}
    for dom in DOMAIN_SCHEMA:
        v = d.get(dom, 0)
        try:
            v = float(v)
        except Exception:
            v = 0.0
        v = max(0.0, min(100.0, v))
        scores[dom] = v
    return scores


# =========================================================
# 🚀 Tab builder
# =========================================================
def build(store, llm=None):
    gr.Markdown("## 🛰️ Daily Check-in (Health Signal Radar)")
    gr.Markdown(
        "Minimal input. You can type or speak. The system detects weak early signals using "
        "**LLM-based semantic scoring + code-based safety + trend monitoring**."
    )

    with gr.Accordion("📝 Daily Inputs (Quick)", open=True):
        with gr.Row():
            energy = gr.Slider(0, 10, value=None, step=1, label="Energy (0–10) (optional)")
            stress = gr.Slider(0, 10, value=None, step=1, label="Stress (0–10) (optional)")
            sleep_quality = gr.Slider(0, 10, value=None, step=1, label="Sleep quality (0–10) (optional)")

        with gr.Row():
            hydration = gr.Slider(0, 10, value=None, step=1, label="Hydration (0–10) (optional)")
            appetite = gr.Slider(0, 10, value=None, step=1, label="Appetite (0–10) (optional)")
            symptom_severity = gr.Slider(0, 10, value=None, step=1, label="Symptom severity (0–10) (optional)")

        narrative = gr.Textbox(
            label="Describe your day (optional)",
            placeholder="e.g., cough after dusty party, calf pain after walking, tired, low water...",
            lines=4,
        )

        voice = gr.Audio(label="Voice note (optional)", type="filepath")
        meal_img = gr.Image(label="Image (optional)", type="filepath")

        exposures = gr.CheckboxGroup(
            [
                "poor sleep",
                "skipped meals",
                "low water intake",
                "travel",
                "crowded place",
                "contact with sick person",
                "dust/smoke exposure",
                "heavy physical work",
                "long screen time",
                "street food / unusual food",
                "long work hours",
            ],
            label="Quick exposures (optional)",
        )

    with gr.Row():
        save_btn = gr.Button("💾 Save check-in", variant="primary")
        analyze_btn = gr.Button("🧠 Analyze recent")
        load_btn = gr.Button("📂 Load recent entries")

    saved_json = gr.JSON(label="Saved daily entry")
    recent_json = gr.JSON(label="Recent daily entries")
    radar_json = gr.JSON(label="Radar scores (LLM output)")
    analysis_md = gr.Markdown()

    # ---------------------------------------------------------
    # Save handler
    # ---------------------------------------------------------
    def save_daily_handler(
        energy, stress, sleep_quality,
        hydration, appetite, symptom_severity,
        narrative, voice_path, image_path, exposures
    ):
        transcript = ""
        if voice_path and (not narrative or narrative.strip() == ""):
            transcript = _transcribe_voice(llm, voice_path)

        final_text = (narrative or "").strip()
        if transcript.strip():
            final_text = transcript.strip()

        entry = {
            "ts": now_iso(),
            "energy": energy,
            "stress": stress,
            "sleep_quality": sleep_quality,
            "hydration": hydration,
            "appetite": appetite,
            "symptom_severity": symptom_severity,
            "narrative": final_text,
            "voice_path": voice_path,
            "image_path": image_path,
            "exposures": exposures or [],
        }

        entry = _clean_optional_payload(entry)
        entry["ts"] = now_iso()

        daily = ensure_list(store.load_json(DAILY_FILE, []))
        daily.append(entry)
        store.save_json(DAILY_FILE, daily)

        return entry

    # ---------------------------------------------------------
    # Load recent handler
    # ---------------------------------------------------------
    def load_recent_handler():
        daily = ensure_list(store.load_json(DAILY_FILE, []))
        return last_n(daily, 14)

    # ---------------------------------------------------------
    # Analyze handler (LLM scoring + code safety + trends)
    # ---------------------------------------------------------
    def analyze_handler():
        baseline = store.load_json(BASELINE_FILE, {})
        daily = ensure_list(store.load_json(DAILY_FILE, []))
        env = ensure_list(store.load_json(ENV_FILE, []))

        recent = last_n(daily, 14)
        if not recent:
            return "⚠️ No daily entries found yet.", [], {}

        latest = recent[-1]
        narrative_text = (latest.get("narrative") or "").strip()

        # red flag override
        red_flags = _scan_red_flags(narrative_text)

        # payload sent to model
        llm_payload = {
            "baseline": baseline,
            "today": {
                "energy": latest.get("energy"),
                "stress": latest.get("stress"),
                "sleep_quality": latest.get("sleep_quality"),
                "hydration": latest.get("hydration"),
                "appetite": latest.get("appetite"),
                "symptom_severity": latest.get("symptom_severity"),
                "narrative": narrative_text,
                "exposures": latest.get("exposures", []),
            },
            "notes": "Return weak-signal scores only. No medical diagnosis.",
        }

        model_out = _llm_score_daily(llm, llm_payload)
        print("\n[daily_checkin] RAW MODEL OUT:\n", model_out, "\n")

        domain_scores_raw = (model_out.get("domain_scores") or {}) if isinstance(model_out, dict) else {}
        domain_scores = _safe_domain_scores(domain_scores_raw)

        primary = model_out.get("primary_signal", "unknown")
        secondary = model_out.get("secondary_signal", "none")
        confidence = model_out.get("confidence", "low")
        reasoning = model_out.get("reasoning", "")
        actions = model_out.get("actions", []) or []
        watchouts = model_out.get("watchouts", []) or []

        # compute overall tier from max score
        max_score = max(domain_scores.values()) if domain_scores else 0.0
        tier = _risk_level(max_score)

        # safety override
        if red_flags:
            tier = "CRITICAL"

        # save computed scores back into latest entry (persist)
        latest["computed_scores"] = domain_scores
        latest["computed_primary"] = primary
        latest["computed_secondary"] = secondary
        latest["computed_confidence"] = confidence
        latest["computed_tier"] = tier

        # write back to file
        daily[-len(recent):] = recent
        store.save_json(DAILY_FILE, daily)

        # trends (based on stored computed_scores history)
        trends = {dom: _compute_trend(daily, dom, window=7) for dom in DOMAIN_SCHEMA}

        # environment hint (optional)
        env_hint = "No clear environment-symptom hint yet (need more data)."
        if env:
            env_hint = "Environment data available, but detailed correlation needs more records."

        # markdown output
        md_lines = []
        md_lines.append("### Today's Health Signal Radar")
        md_lines.append(f"- **Risk Level:** **{tier}**")
        md_lines.append(f"- **Primary signal:** **{primary}**")
        md_lines.append(f"- **Secondary signal:** **{secondary}**")
        md_lines.append(f"- **Confidence:** **{confidence}**")

        if reasoning:
            md_lines.append("\n### Why this was detected")
            md_lines.append(reasoning)

        if actions:
            md_lines.append("\n### Suggested next steps (safe)")
            for a in actions[:6]:
                md_lines.append(f"- {a}")

        md_lines.append("\n### Radar Scores (0–100)")
        for dom in DOMAIN_SCHEMA:
            md_lines.append(f"- **{dom}**: {domain_scores.get(dom, 0):.0f}/100 ({_risk_level(domain_scores.get(dom, 0))})")

        md_lines.append("\n### Trend (last 7 days)")
        for dom in DOMAIN_SCHEMA:
            md_lines.append(f"- **{dom}**: {trends.get(dom, 'n/a')}")

        md_lines.append("\n### Environment hint")
        md_lines.append(f"- {env_hint}")

        if red_flags:
            md_lines.append("\n### 🚨 Safety Override")
            md_lines.append(
                "- A possible red-flag phrase was detected in your text.\n"
                "- If you have severe breathing difficulty, chest pain, fainting, confusion, or severe symptoms: seek urgent medical care."
            )

        if watchouts:
            md_lines.append("\n### Watch-outs (when to seek help)")
            for w in watchouts[:6]:
                md_lines.append(f"- {w}")

        return "\n".join(md_lines), recent, domain_scores

    # ---------------------------------------------------------
    # Wiring
    # ---------------------------------------------------------
    save_btn.click(
        fn=save_daily_handler,
        inputs=[
            energy, stress, sleep_quality,
            hydration, appetite, symptom_severity,
            narrative, voice, meal_img, exposures
        ],
        outputs=[saved_json],
    )

    load_btn.click(fn=load_recent_handler, inputs=[], outputs=[recent_json])

    analyze_btn.click(fn=analyze_handler, inputs=[], outputs=[analysis_md, recent_json, radar_json])

    return {"on_load": [(load_recent_handler, [], [recent_json])]}
