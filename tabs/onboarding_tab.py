from __future__ import annotations

import gradio as gr

from core.config import BASELINE_FILE
from core.utils import now_iso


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

        if isinstance(v, list):
            v2 = [x for x in v if isinstance(x, str) and x.strip() != ""]
            if not v2:
                continue
            cleaned[k] = v2
            continue

        if isinstance(v, (int, float)):
            if v == 0:
                continue
            cleaned[k] = v
            continue

        cleaned[k] = v

    return cleaned


def build(store, llm=None):
    gr.Markdown("## 🧾 Onboarding & Baseline Profile")
    gr.Markdown(
        "All fields are optional. Fill only what you want. "
        "The app will save **only the values you entered** (no empty or zero placeholders)."
    )

    with gr.Accordion("👤 Basic Demographics", open=False):
        with gr.Row():
            full_name = gr.Textbox(label="Full name (optional)", placeholder="(not required)")
            age = gr.Number(label="Age (optional)", value=None, precision=0)

        with gr.Row():
            sex = gr.Dropdown(
                ["", "Female", "Male", "Other", "Prefer not to say"],
                label="Sex (optional)",
                value="",
            )
            country = gr.Textbox(label="Country (optional)", placeholder="e.g., Yemen")
            city = gr.Textbox(label="City (optional)", placeholder="e.g., Sana'a")

        with gr.Row():
            height_cm = gr.Number(label="Height (cm) (optional)", value=None)
            weight_kg = gr.Number(label="Weight (kg) (optional)", value=None)

    with gr.Accordion("🩺 Vital Signs & Baseline Measurements", open=False):
        with gr.Row():
            bp_systolic = gr.Number(label="Blood Pressure Systolic (mmHg) (optional)", value=None, precision=0)
            bp_diastolic = gr.Number(label="Blood Pressure Diastolic (mmHg) (optional)", value=None, precision=0)

        with gr.Row():
            resting_hr = gr.Number(label="Resting Heart Rate (bpm) (optional)", value=None, precision=0)
            spo2 = gr.Number(label="Typical SpO₂ (%) (optional)", value=None, precision=0)

        with gr.Row():
            temp_c = gr.Number(label="Typical Temperature (°C) (optional)", value=None)
            glucose_mgdl = gr.Number(label="Fasting Glucose (mg/dL) (optional)", value=None)

    with gr.Accordion("🧬 Medical History", open=False):
        known_conditions = gr.Textbox(
            label="Known medical conditions (optional)",
            placeholder="e.g., hypertension, diabetes, asthma, thyroid disorder",
            lines=3,
        )

        allergies = gr.Textbox(
            label="Allergies (optional)",
            placeholder="e.g., penicillin, peanuts",
            lines=2,
        )

        meds = gr.Textbox(
            label="Medications (optional)",
            placeholder="e.g., metformin, amlodipine, inhaler",
            lines=3,
        )

        vaccines = gr.Textbox(
            label="Vaccination notes (optional)",
            placeholder="e.g., COVID booster 2024, influenza vaccine 2025",
            lines=2,
        )

        with gr.Row():
            pregnancy = gr.Dropdown(
                ["", "No", "Yes", "Not applicable"],
                label="Pregnancy (optional)",
                value="",
            )
            chronic_pain = gr.Dropdown(
                ["", "No", "Yes"],
                label="Chronic pain (optional)",
                value="",
            )

    with gr.Accordion("🧠 Mental Health & Stress Baseline", open=False):
        with gr.Row():
            baseline_stress = gr.Slider(0, 10, value=None, step=1, label="Typical stress level (0–10) (optional)")
            baseline_mood = gr.Slider(0, 10, value=None, step=1, label="Typical mood (0–10) (optional)")

        with gr.Row():
            anxiety_history = gr.Dropdown(["", "No", "Yes"], label="History of anxiety (optional)", value="")
            depression_history = gr.Dropdown(["", "No", "Yes"], label="History of depression (optional)", value="")

        mental_notes = gr.Textbox(
            label="Mental health notes (optional)",
            placeholder="Anything important (burnout, panic episodes, sleep-related anxiety, etc.)",
            lines=3,
        )

    with gr.Accordion("😴 Sleep Profile", open=False):
        with gr.Row():
            typical_sleep_hours = gr.Number(label="Typical sleep hours/night (optional)", value=None)
            sleep_quality = gr.Slider(0, 10, value=None, step=1, label="Typical sleep quality (0–10) (optional)")

        with gr.Row():
            snoring = gr.Dropdown(["", "No", "Yes", "Not sure"], label="Snoring (optional)", value="")
            apnea = gr.Dropdown(["", "No", "Yes", "Not sure"], label="Sleep apnea diagnosis (optional)", value="")

        sleep_notes = gr.Textbox(
            label="Sleep notes (optional)",
            placeholder="e.g., insomnia, shift work, frequent awakenings",
            lines=3,
        )

    with gr.Accordion("🏃 Lifestyle & Activity", open=False):
        with gr.Row():
            activity_level = gr.Dropdown(
                ["", "Sedentary", "Lightly active", "Moderately active", "Very active"],
                label="Activity level (optional)",
                value="",
            )
            typical_steps = gr.Number(label="Typical daily steps (optional)", value=None)

        with gr.Row():
            exercise_days = gr.Number(label="Exercise days/week (optional)", value=None, precision=0)
            exercise_type = gr.Textbox(label="Exercise type (optional)", placeholder="walking, gym, football, etc.")

        with gr.Row():
            smoking = gr.Dropdown(["", "No", "Yes", "Former"], label="Smoking (optional)", value="")
            shisha = gr.Dropdown(["", "No", "Yes", "Former"], label="Shisha (optional)", value="")

        with gr.Row():
            caffeine = gr.Dropdown(["", "Low", "Moderate", "High"], label="Caffeine intake (optional)", value="")
            alcohol = gr.Dropdown(["", "No", "Yes", "Occasionally"], label="Alcohol (optional)", value="")

    with gr.Accordion("🥗 Nutrition & Hydration", open=False):
        with gr.Row():
            water_liters = gr.Number(label="Typical water intake/day (liters) (optional)", value=None)
            diet_type = gr.Dropdown(
                ["", "Balanced", "High carb", "High protein", "Vegetarian", "Vegan", "Keto", "Other"],
                label="Diet type (optional)",
                value="",
            )

        with gr.Row():
            fruit_veg = gr.Dropdown(["", "Low", "Moderate", "High"], label="Fruit/vegetable intake (optional)", value="")
            salt = gr.Dropdown(["", "Low", "Moderate", "High"], label="Salt intake (optional)", value="")

        nutrition_notes = gr.Textbox(
            label="Nutrition notes (optional)",
            placeholder="e.g., frequent fast food, low appetite, iron deficiency concerns",
            lines=3,
        )

    with gr.Accordion("🧑‍💻 Work Context & Daily Environment", open=False):
        with gr.Row():
            work_type = gr.Dropdown(
                ["", "Office", "Field", "Remote", "Mixed"],
                label="Work type (optional)",
                value="",
            )
            sitting_hours = gr.Number(label="Sitting hours/day (optional)", value=None)

        with gr.Row():
            screen_hours = gr.Number(label="Screen time hours/day (optional)", value=None)
            night_shift = gr.Dropdown(["", "No", "Yes", "Sometimes"], label="Night shifts (optional)", value="")

        with gr.Row():
            air_conditioning = gr.Dropdown(["", "No", "Yes"], label="Air conditioning exposure (optional)", value="")
            dust_exposure = gr.Dropdown(["", "Low", "Moderate", "High"], label="Dust exposure (optional)", value="")

        work_notes = gr.Textbox(
            label="Work notes (optional)",
            placeholder="e.g., long meetings, high deadlines, heavy travel",
            lines=3,
        )

    with gr.Accordion("📍 Travel & Exposure Baseline", open=False):
        with gr.Row():
            travel_frequency = gr.Dropdown(
                ["", "Rare", "Monthly", "Weekly", "Frequent"],
                label="Travel frequency (optional)",
                value="",
            )
            high_risk_area = gr.Dropdown(["", "No", "Yes", "Sometimes"], label="Visits high-risk areas (optional)", value="")

        with gr.Row():
            animal_contact = gr.Dropdown(["", "No", "Yes"], label="Animal contact (optional)", value="")
            healthcare_worker = gr.Dropdown(["", "No", "Yes"], label="Healthcare worker (optional)", value="")

        exposure_notes = gr.Textbox(
            label="Exposure notes (optional)",
            placeholder="e.g., hospital exposure, lab exposure, poultry farms, markets",
            lines=3,
        )

    with gr.Accordion("⚙️ Personal Preferences (Optional)", open=False):
        with gr.Row():
            language_pref = gr.Dropdown(["", "English", "Arabic"], label="Preferred language (optional)", value="")
            advice_style = gr.Dropdown(
                ["", "Short and direct", "Detailed explanation", "Scientific style"],
                label="Advice style preference (optional)",
                value="",
            )

        privacy_notes = gr.Textbox(
            label="Privacy notes (optional)",
            placeholder="Any fields you do not want to store (e.g., name, location).",
            lines=2,
        )

    save_btn = gr.Button("💾 Save baseline profile", variant="primary")
    load_btn = gr.Button("📂 Load baseline into form")
    baseline_out = gr.JSON(label="Stored baseline profile")

    def save_baseline_handler(*vals):
        keys = [
            "full_name","age","sex","country","city","height_cm","weight_kg",
            "bp_systolic","bp_diastolic","resting_hr","spo2","temp_c","glucose_mgdl",
            "known_conditions","allergies","medications","vaccines","pregnancy","chronic_pain",
            "baseline_stress","baseline_mood","anxiety_history","depression_history","mental_notes",
            "typical_sleep_hours","sleep_quality","snoring","apnea","sleep_notes",
            "activity_level","typical_steps","exercise_days","exercise_type",
            "smoking","shisha","caffeine","alcohol",
            "water_liters","diet_type","fruit_veg","salt","nutrition_notes",
            "work_type","sitting_hours","screen_hours","night_shift","air_conditioning","dust_exposure","work_notes",
            "travel_frequency","high_risk_area","animal_contact","healthcare_worker","exposure_notes",
            "language_pref","advice_style","privacy_notes"
        ]

        baseline = {"ts": now_iso()}
        for k, v in zip(keys, vals):
            baseline[k] = v

        baseline = _clean_optional_payload(baseline)
        baseline["ts"] = now_iso()

        store.save_json(BASELINE_FILE, baseline)
        return baseline

    def load_baseline_handler():
        baseline = store.load_json(BASELINE_FILE, {})
        if not isinstance(baseline, dict):
            baseline = {}

        def g(key, default):
            v = baseline.get(key, default)
            if v is None:
                return default
            return v

        # return values to refill the form (same order as outputs list)
        return (
            g("full_name", ""),
            g("age", None),
            g("sex", ""),
            g("country", ""),
            g("city", ""),
            g("height_cm", None),
            g("weight_kg", None),
            g("bp_systolic", None),
            g("bp_diastolic", None),
            g("resting_hr", None),
            g("spo2", None),
            g("temp_c", None),
            g("glucose_mgdl", None),
            g("known_conditions", ""),
            g("allergies", ""),
            g("medications", ""),
            g("vaccines", ""),
            g("pregnancy", ""),
            g("chronic_pain", ""),
            g("baseline_stress", None),
            g("baseline_mood", None),
            g("anxiety_history", ""),
            g("depression_history", ""),
            g("mental_notes", ""),
            g("typical_sleep_hours", None),
            g("sleep_quality", None),
            g("snoring", ""),
            g("apnea", ""),
            g("sleep_notes", ""),
            g("activity_level", ""),
            g("typical_steps", None),
            g("exercise_days", None),
            g("exercise_type", ""),
            g("smoking", ""),
            g("shisha", ""),
            g("caffeine", ""),
            g("alcohol", ""),
            g("water_liters", None),
            g("diet_type", ""),
            g("fruit_veg", ""),
            g("salt", ""),
            g("nutrition_notes", ""),
            g("work_type", ""),
            g("sitting_hours", None),
            g("screen_hours", None),
            g("night_shift", ""),
            g("air_conditioning", ""),
            g("dust_exposure", ""),
            g("work_notes", ""),
            g("travel_frequency", ""),
            g("high_risk_area", ""),
            g("animal_contact", ""),
            g("healthcare_worker", ""),
            g("exposure_notes", ""),
            g("language_pref", ""),
            g("advice_style", ""),
            g("privacy_notes", ""),
            baseline,
        )

    # Save wiring
    save_btn.click(
        fn=save_baseline_handler,
        inputs=[
            full_name, age, sex, country, city, height_cm, weight_kg,
            bp_systolic, bp_diastolic, resting_hr, spo2, temp_c, glucose_mgdl,
            known_conditions, allergies, meds, vaccines, pregnancy, chronic_pain,
            baseline_stress, baseline_mood, anxiety_history, depression_history, mental_notes,
            typical_sleep_hours, sleep_quality, snoring, apnea, sleep_notes,
            activity_level, typical_steps, exercise_days, exercise_type,
            smoking, shisha, caffeine, alcohol,
            water_liters, diet_type, fruit_veg, salt, nutrition_notes,
            work_type, sitting_hours, screen_hours, night_shift, air_conditioning, dust_exposure, work_notes,
            travel_frequency, high_risk_area, animal_contact, healthcare_worker, exposure_notes,
            language_pref, advice_style, privacy_notes
        ],
        outputs=[baseline_out],
    )

    # Load wiring (fills form + updates json output)
    load_btn.click(
        fn=load_baseline_handler,
        inputs=[],
        outputs=[
            full_name, age, sex, country, city, height_cm, weight_kg,
            bp_systolic, bp_diastolic, resting_hr, spo2, temp_c, glucose_mgdl,
            known_conditions, allergies, meds, vaccines, pregnancy, chronic_pain,
            baseline_stress, baseline_mood, anxiety_history, depression_history, mental_notes,
            typical_sleep_hours, sleep_quality, snoring, apnea, sleep_notes,
            activity_level, typical_steps, exercise_days, exercise_type,
            smoking, shisha, caffeine, alcohol,
            water_liters, diet_type, fruit_veg, salt, nutrition_notes,
            work_type, sitting_hours, screen_hours, night_shift, air_conditioning, dust_exposure, work_notes,
            travel_frequency, high_risk_area, animal_contact, healthcare_worker, exposure_notes,
            language_pref, advice_style, privacy_notes,
            baseline_out
        ],
    )

    # Auto load on app start
    return {"on_load": [(load_baseline_handler, [], [
        full_name, age, sex, country, city, height_cm, weight_kg,
        bp_systolic, bp_diastolic, resting_hr, spo2, temp_c, glucose_mgdl,
        known_conditions, allergies, meds, vaccines, pregnancy, chronic_pain,
        baseline_stress, baseline_mood, anxiety_history, depression_history, mental_notes,
        typical_sleep_hours, sleep_quality, snoring, apnea, sleep_notes,
        activity_level, typical_steps, exercise_days, exercise_type,
        smoking, shisha, caffeine, alcohol,
        water_liters, diet_type, fruit_veg, salt, nutrition_notes,
        work_type, sitting_hours, screen_hours, night_shift, air_conditioning, dust_exposure, work_notes,
        travel_frequency, high_risk_area, animal_contact, healthcare_worker, exposure_notes,
        language_pref, advice_style, privacy_notes,
        baseline_out
    ])]}
