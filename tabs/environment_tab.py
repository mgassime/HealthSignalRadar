from __future__ import annotations

import gradio as gr

from core.config import ENV_FILE
from core.logic import fetch_environment
from core.utils import ensure_list, last_n, now_iso


def build(store, llm=None):
    gr.Markdown("## Environment: Weather & Pollution (MVP)")
    gr.Markdown("Add environmental context (manual or stub fetch). Later, connect real APIs (with permission).")

    # ✅ Default location set
    location = gr.Textbox(
        label="Location label (optional)",
        value="Barcelona, Spain",
        placeholder="e.g., Barcelona, Spain"
    )

    fetch_btn = gr.Button("Fetch environment (stub)", variant="secondary")

    with gr.Row():
        temp_c = gr.Number(label="Temperature °C (manual)", value=None)
        humidity_pct = gr.Number(label="Humidity % (manual)", value=None)
        aqi = gr.Number(label="AQI (manual)", value=None)

    with gr.Row():
        pm25 = gr.Number(label="PM2.5 (manual)", value=None)
        pm10 = gr.Number(label="PM10 (manual)", value=None)
        env_notes = gr.Textbox(label="Notes (optional)", placeholder="Dust storm, heatwave, cold snap, etc.", lines=2)

    save_btn = gr.Button("Save environment record", variant="primary")
    recent_env = gr.JSON(label="Recent environment records")

    def fetch_env_handler(location: str):
         return fetch_environment(location)


    def save_env_handler(location, temp_c, humidity_pct, aqi, pm25, pm10, env_notes):
        rec = {
            "ts": now_iso(),
            "location": location or "unknown",
            "temp_c": temp_c,
            "humidity_pct": humidity_pct,
            "aqi": aqi,
            "pm25": pm25,
            "pm10": pm10,
            "notes": env_notes or "",
        }
        env = ensure_list(store.load_json(ENV_FILE, []))
        env.append(rec)
        store.save_json(ENV_FILE, env)
        return last_n(env, 14)

    def load_recent_env_handler():
        env = ensure_list(store.load_json(ENV_FILE, []))
        return last_n(env, 14)

    fetch_btn.click(fn=fetch_env_handler, inputs=[location], outputs=[recent_env])
    save_btn.click(
        fn=save_env_handler,
        inputs=[location, temp_c, humidity_pct, aqi, pm25, pm10, env_notes],
        outputs=[recent_env],
    )

    return {"on_load": [(load_recent_env_handler, [], [recent_env])]}
