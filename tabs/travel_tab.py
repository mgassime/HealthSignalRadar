from __future__ import annotations

import gradio as gr
from typing import Any, Dict, List

from core.config import TRAVEL_FILE
from core.utils import now_iso


def _safe_load(store, filename: str, default):
    try:
        return store.load_json(filename, default)
    except Exception:
        return default


def _safe_save(store, filename: str, obj: Any):
    try:
        store.save_json(filename, obj)
    except Exception as e:
        print(f"[travel] ⚠️ save failed: {e}")


def _llm_generate(llm, prompt: str) -> str:
    """
    Tries common calling patterns. Always returns Markdown text (not JSON).
    """
    if llm is None:
        return (
            "### ⚠️ Personalized advice unavailable (safe placeholder)\n"
            "- No AI provider available (missing keys / offline).\n\n"
            "**What you can do now:**\n"
            "- Continue logging daily entries for 7+ days.\n"
            "- If you feel unwell or symptoms worsen, seek medical advice.\n\n"
            "**Red flags (seek urgent care):**\n"
            "- Chest pain, severe breathlessness, fainting, high fever, severe dehydration, or sudden weakness."
        )

    # llm.generate(prompt) pattern
    try:
        if hasattr(llm, "generate") and callable(llm.generate):
            text = llm.generate(prompt)
            return str(text) if text is not None else "⚠️ AI returned empty output."
    except Exception as e:
        print(f"[travel] llm.generate failed: {e}")

    # llm(prompt) pattern
    try:
        if callable(llm):
            text = llm(prompt)
            return str(text) if text is not None else "⚠️ AI returned empty output."
    except Exception as e:
        print(f"[travel] llm() failed: {e}")

    return (
        "### ⚠️ Personalized advice unavailable (safe placeholder)\n"
        "- AI model is not responding.\n\n"
        "**Actions:**\n"
        "- Continue logging daily entries for 7+ days.\n"
        "- Seek medical advice if symptoms worsen.\n\n"
        "**Red flags:**\n"
        "- Chest pain, severe breathlessness, fainting, high fever, severe dehydration, or sudden weakness."
    )


def _planning_prompt(destination: str, start: str, end: str, trip_type: str, activities: List[str], notes: str) -> str:
    return f"""
You are a travel health and risk advisor inside a Workday Health AI assistant.

Generate a clear, structured, practical pre-travel guidance for the user.

User travel plan:
- Destination: {destination}
- Start date: {start}
- End date: {end}
- Trip type: {trip_type}
- Planned activities: {", ".join(activities) if activities else "None provided"}
- Notes: {notes}

Your response MUST be in Markdown and include:
1) Risk overview (destination-based, generalized)
2) Vaccination & prevention checklist (general, do not invent exact vaccine requirements)
3) Food and water safety advice
4) Mosquito/vector precautions (if relevant)
5) Respiratory/crowd precautions (if relevant)
6) Medical kit checklist
7) Red flags / when to seek urgent care
8) A short "Before departure checklist"

Rules:
- Do NOT claim exact epidemiological facts unless the user provided them.
- Be conservative and safe.
- Do not provide prescription-level medical instructions.
- Mention that final medical advice should follow local public health guidance.
""".strip()


def _post_travel_prompt(
    destination: str,
    return_date: str,
    crowd: int,
    sick: bool,
    food: bool,
    mosquito: bool,
    symptoms: List[str],
    notes: str
) -> str:
    return f"""
You are a travel medicine assistant.

The user has returned from travel and wants post-travel health monitoring advice.

Travel details:
- Destination: {destination}
- Return date: {return_date}
- Crowd exposure (0-10): {crowd}
- Contact with sick people: {sick}
- Food/water exposure risk: {food}
- Mosquito exposure: {mosquito}
- Symptoms: {", ".join(symptoms) if symptoms else "None"}
- Notes: {notes}

Generate a structured Markdown response that includes:
1) Post-travel risk interpretation (based on exposures)
2) Symptom monitoring recommendations
3) Incubation window guidance (general ranges only, no fake precision)
4) Advice for hydration and recovery
5) Red flags requiring urgent medical evaluation
6) A short summary checklist for the next 7-14 days

Rules:
- If symptoms include fever, warn strongly about evaluation.
- Do not diagnose.
- Be safe and practical.
""".strip()


def _personal_risk_prompt(destination: str, baseline: Dict[str, Any], summary_text: str) -> str:
    return f"""
You are a travel health assistant.

Write a clear, practical, user-friendly response in **Markdown** (NOT JSON).
Your tone and structure must match the style of the "pre-travel insights" and "post-travel insights" outputs.

Destination: {destination or "Not specified"}

User baseline profile (JSON, may be incomplete):
{baseline}

User general health summary (TEXT placeholder for now):
{summary_text}

Your response MUST include:
1) Personalized risk overview (only based on baseline profile; do not invent conditions)
2) Preparation before travel (meds, documents, supplies)
3) Exposure precautions tailored to the profile (crowds, food/water, mosquito, long flights)
4) What to monitor after travel (if relevant)
5) Red flags / when to seek urgent care
6) A short checklist (bullet points)

Rules:
- Do not diagnose.
- Do not prescribe medications.
- If baseline is empty or missing fields, give general safe advice.
- Do NOT output JSON under any circumstances.
""".strip()


def build(store, llm=None):
    gr.Markdown("## 🌍 Travel & Exposure")
    gr.Markdown(
        "This module supports both **travel planning (before travel)** and **recent travel follow-up (after travel)**.\n\n"
        "All insights are generated using the AI model."
    )

    def load_travel_history():
        raw = _safe_load(store, TRAVEL_FILE, [])
        if isinstance(raw, list):
            return raw
        if isinstance(raw, dict) and raw:
            return [raw]
        return []

    def save_travel_history(history: List[Dict[str, Any]]):
        _safe_save(store, TRAVEL_FILE, history)

    with gr.Tabs():

        # ==================================================
        # TAB 1: TRAVEL PLANNING (BEFORE TRAVEL)
        # ==================================================
        with gr.Tab("🧳 Planning a Trip"):

            gr.Markdown("### ✈️ Plan a Travel Entry (Before You Travel)")
            gr.Markdown("Enter your destination and travel details to get AI-powered insights before departure.")

            plan_destination = gr.Textbox(label="Destination", placeholder="Example: Cairo, Egypt")
            plan_start = gr.Textbox(label="Travel start date (optional)", placeholder="YYYY-MM-DD")
            plan_end = gr.Textbox(label="Travel end date (optional)", placeholder="YYYY-MM-DD")

            plan_trip_type = gr.Dropdown(
                ["Leisure", "Business", "Humanitarian Mission", "Family Visit", "Medical Travel", "Other"],
                value="Leisure",
                label="Trip type"
            )

            plan_activities = gr.CheckboxGroup(
                ["Crowded events", "Hospitals/clinics", "Rural travel", "Hiking/forests", "Sea/Swimming", "Long flights"],
                label="Planned activities"
            )

            plan_notes = gr.Textbox(
                label="Additional notes",
                placeholder="Example: I will attend a large conference and stay in shared accommodation.",
                lines=3
            )

            plan_save_btn = gr.Button("Save travel plan", variant="primary")
            plan_out = gr.JSON(label="Saved plan record")

            plan_insights_btn = gr.Button("Generate AI travel planning insights")
            plan_insights_out = gr.Markdown()

            def save_planning_entry(dest, start, end, trip_type, activities, notes):
                history = load_travel_history()
                obj = {
                    "ts": now_iso(),
                    "type": "planned_travel",
                    "destination": dest or "",
                    "start_date": start or "",
                    "end_date": end or "",
                    "trip_type": trip_type or "",
                    "planned_activities": activities or [],
                    "notes": notes or ""
                }
                history.append(obj)
                save_travel_history(history)
                return obj

            def generate_planning_insights(dest, start, end, trip_type, activities, notes):
                prompt = _planning_prompt(
                    dest or "",
                    start or "",
                    end or "",
                    trip_type or "",
                    activities or [],
                    notes or ""
                )
                return _llm_generate(llm, prompt)

            plan_save_btn.click(
                fn=save_planning_entry,
                inputs=[plan_destination, plan_start, plan_end, plan_trip_type, plan_activities, plan_notes],
                outputs=[plan_out]
            )

            plan_insights_btn.click(
                fn=generate_planning_insights,
                inputs=[plan_destination, plan_start, plan_end, plan_trip_type, plan_activities, plan_notes],
                outputs=[plan_insights_out]
            )

        # ==================================================
        # TAB 2: RECENT TRAVEL (AFTER RETURN)
        # ==================================================
        with gr.Tab("🩺 Recent Travel Follow-up"):

            gr.Markdown("### 🧾 Log Recent Travel (After You Return)")
            gr.Markdown("Record travel exposures and symptoms to get AI-powered post-travel guidance.")

            recent_destination = gr.Textbox(label="Where did you travel?", placeholder="Example: Addis Ababa, Ethiopia")
            return_date = gr.Textbox(label="Return date (optional)", placeholder="YYYY-MM-DD")

            crowd_exposure = gr.Slider(0, 10, value=0, step=1, label="Crowded exposure (0–10)")
            sick_contact = gr.Checkbox(label="Had contact with sick people?")
            food_risk = gr.Checkbox(label="Possible unsafe food/water exposure?")
            mosquito_exposure = gr.Checkbox(label="Mosquito exposure suspected?")

            symptoms = gr.CheckboxGroup(
                ["Fever", "Cough", "Sore throat", "Diarrhea", "Vomiting", "Fatigue", "Rash", "Headache", "Joint pain"],
                label="Symptoms noticed after travel"
            )

            follow_notes = gr.Textbox(label="Notes", placeholder="Any details about the trip or exposures?", lines=3)

            follow_save_btn = gr.Button("Save recent travel log", variant="primary")
            follow_out = gr.JSON(label="Saved travel record")

            post_insights_btn = gr.Button("Generate AI post-travel insights")
            post_insights_out = gr.Markdown()

            def save_recent_travel(dest, ret_date, crowd, sick, food, mosquito, symptoms, notes):
                history = load_travel_history()
                obj = {
                    "ts": now_iso(),
                    "type": "recent_travel",
                    "destination": dest or "",
                    "return_date": ret_date or "",
                    "crowd_exposure": crowd,
                    "sick_contact": bool(sick),
                    "food_water_risk": bool(food),
                    "mosquito_exposure": bool(mosquito),
                    "symptoms": symptoms or [],
                    "notes": notes or ""
                }
                history.append(obj)
                save_travel_history(history)
                return obj

            def generate_post_travel_insights(dest, ret_date, crowd, sick, food, mosquito, symptoms, notes):
                prompt = _post_travel_prompt(
                    dest or "",
                    ret_date or "",
                    int(crowd),
                    bool(sick),
                    bool(food),
                    bool(mosquito),
                    symptoms or [],
                    notes or ""
                )
                return _llm_generate(llm, prompt)

            follow_save_btn.click(
                fn=save_recent_travel,
                inputs=[recent_destination, return_date, crowd_exposure, sick_contact, food_risk, mosquito_exposure, symptoms, follow_notes],
                outputs=[follow_out]
            )

            post_insights_btn.click(
                fn=generate_post_travel_insights,
                inputs=[recent_destination, return_date, crowd_exposure, sick_contact, food_risk, mosquito_exposure, symptoms, follow_notes],
                outputs=[post_insights_out]
            )

        # ==================================================
        # TAB 3: PERSONALIZED RISK ADVICE
        # ==================================================
        with gr.Tab("⚠️ Personalized Risk Advice"):

            gr.Markdown("### 🧠 AI Personalized Travel Risk Advice")
            gr.Markdown(
                "This uses your saved health profile data and generates personalized travel advice.\n\n"
                "**Inputs:**\n"
                "- `data/baseline_profile.json`\n"
                "- `data/summary.json` (placeholder for now)"
            )

            risk_destination = gr.Textbox(label="Destination (optional)", placeholder="Example: Riyadh / Cairo / Hodeidah")
            risk_btn = gr.Button("Generate personalized AI advice", variant="primary")
            risk_out = gr.Markdown()

            def risk_advice_handler(destination):
                baseline = _safe_load(store, "baseline_profile.json", {})

                # Summary placeholder text (replace later with real generated summary)
                summary_text = (
                    "You have a general health summary available, but the live summary engine is not connected yet. "
                    "Placeholder summary: Overall health status is unknown; recent trends not available; "
                    "recommended to keep logging sleep, stress, hydration, and symptoms consistently."
                )

                prompt = _personal_risk_prompt(destination or "", baseline, summary_text)
                return _llm_generate(llm, prompt)

            risk_btn.click(
                fn=risk_advice_handler,
                inputs=[risk_destination],
                outputs=[risk_out]
            )

    travel_history_json = gr.JSON(label="📌 Saved Travel History (All Entries)")

    def load_all_history():
        return load_travel_history()

    return {
        "on_load": [
            (load_all_history, [], [travel_history_json])
        ]
    }
