from __future__ import annotations

import gradio as gr

from core.context import build_context_snapshot, run_inference_snapshot
from core.prompts import USER_PROMPT_TEMPLATE


def build(store, llm=None):
    gr.Markdown("## Model & Prompts (MVP)")
    gr.Markdown(
        "Runs inference using baseline + recent data. "
        "Provider is chosen automatically (OpenAI/Gemini/Groq/Ollama/Placeholder) based on your environment."
    )

    run_btn = gr.Button("Run inference on snapshot", variant="primary")
    snapshot_json = gr.JSON(label="Context snapshot")
    output_json = gr.JSON(label="Model output (JSON)")

    gr.Markdown("### Prompt preview (editable later)")
    prompt_preview = gr.Textbox(label="Prompt (read-only in MVP)", value=USER_PROMPT_TEMPLATE, lines=10)

    def run_model_handler():
        snapshot = build_context_snapshot(store)
        result = run_inference_snapshot(store)
        return snapshot, result

    run_btn.click(fn=run_model_handler, inputs=[], outputs=[snapshot_json, output_json])

    return {}
