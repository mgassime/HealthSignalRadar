from __future__ import annotations

import gradio as gr

from core.config import BEHAVIOR_FILE
from core.utils import now_iso


def build(store, llm=None):
    gr.Markdown("## Social & Behavioral Stress Signals (MVP)")
    gr.Markdown("Manual proxies for burnout/behavioral drift. Later: connect device signals (with permission).")

    night_phone = gr.Slider(0, 10, value=0, step=1, label="Night phone usage (0–10)")
    social_withdrawal = gr.Slider(0, 10, value=0, step=1, label="Feeling socially withdrawn (0–10)")
    low_motivation = gr.Slider(0, 10, value=0, step=1, label="Low motivation (0–10)")
    save_btn = gr.Button("Save behavioral signals", variant="primary")
    out_json = gr.JSON(label="Saved behavioral snapshot")

    def save_behavior_handler(night_phone, social_withdrawal, low_motivation):
        obj = {
            "ts": now_iso(),
            "night_phone": night_phone,
            "social_withdrawal": social_withdrawal,
            "low_motivation": low_motivation,
        }
        store.save_json(BEHAVIOR_FILE, obj)
        return obj

    def load_behavior():
        return store.load_json(BEHAVIOR_FILE, {})

    save_btn.click(fn=save_behavior_handler, inputs=[night_phone, social_withdrawal, low_motivation], outputs=[out_json])

    return {"on_load": [(load_behavior, [], [out_json])]}
