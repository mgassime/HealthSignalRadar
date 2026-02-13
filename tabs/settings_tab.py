from __future__ import annotations

import gradio as gr

from core.config import (
    DATA_DIR,
    DAILY_FILE,
    ENV_FILE,
    OUTBREAK_FILE,
    LOCATION_FILE,
    KEYWORDS_FILE,
)
from core.context import generate_location_keyword_pack


def build(store, llm=None):
    gr.Markdown("## Settings & Privacy")
    gr.Markdown("Local-first storage. Use the controls below to manage your stored data.")

    gr.Markdown(f"- Data directory: `{DATA_DIR.resolve()}`")

    saved_loc = store.load_json(LOCATION_FILE, {})
    default_location = saved_loc.get("location", "Barcelona, Spain")

    gr.Markdown("### Location (used for outbreak + Google Trends context)")
    location_input = gr.Textbox(label="Your location", value=default_location, placeholder="e.g., Sana'a, Yemen")

    with gr.Row():
        save_location_btn = gr.Button("Save location", variant="primary")
        generate_keywords_btn = gr.Button("Generate local symptom keywords (AI)", variant="secondary")

    keywords_preview = gr.JSON(label="Keyword pack (stored locally)")

    gr.Markdown("### Data management")
    with gr.Row():
        delete_daily = gr.Button("Delete daily entries", variant="stop")
        delete_env = gr.Button("Delete environment records", variant="stop")
        delete_all = gr.Button("Delete ALL data", variant="stop")

    status = gr.Markdown()

    def save_location_handler(location: str):
        location = (location or "").strip()
        if not location:
            location = "Barcelona, Spain"
        store.save_json(LOCATION_FILE, {"location": location})
        return f"✅ Location saved: **{location}**"

    def generate_keywords_handler(location: str):
        location = (location or "").strip()
        if not location:
            location = "Barcelona, Spain"
        kw = generate_location_keyword_pack(location)
        store.save_json(KEYWORDS_FILE, kw)
        msg = "✅ Keyword pack generated and saved."
        if isinstance(kw, dict) and kw.get("error"):
            msg = f"⚠️ Keyword generation failed: {kw.get('error')}"
        return msg, kw

    def load_keywords_handler():
        return store.load_json(KEYWORDS_FILE, {})

    def delete_daily_handler():
        store.delete(DAILY_FILE)
        return "✅ Deleted daily entries."

    def delete_env_handler():
        store.delete(ENV_FILE)
        return "✅ Deleted environment records."

    def delete_all_handler():
        store.delete_all()
        # also clear outbreak cache in UI expectation
        store.delete(OUTBREAK_FILE)
        return "✅ Deleted ALL stored data."

    save_location_btn.click(fn=save_location_handler, inputs=[location_input], outputs=[status])
    generate_keywords_btn.click(fn=generate_keywords_handler, inputs=[location_input], outputs=[status, keywords_preview])

    delete_daily.click(fn=delete_daily_handler, inputs=[], outputs=[status])
    delete_env.click(fn=delete_env_handler, inputs=[], outputs=[status])
    delete_all.click(fn=delete_all_handler, inputs=[], outputs=[status])

    return {"on_load": [(load_keywords_handler, [], [keywords_preview])]}
