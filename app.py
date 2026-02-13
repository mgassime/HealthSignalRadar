from __future__ import annotations

import gradio as gr

from core.config import APP_NAME, DATA_DIR
from core.store import LocalStore
from core.model_client import call_model
from tab_registry import TAB_BUILDERS


def build_app() -> gr.Blocks:
    store = LocalStore(DATA_DIR)

    on_load_events = []

    # ✅ model function passed to tabs
    llm = call_model

    with gr.Blocks(title=APP_NAME) as demo:
        for label, builder in TAB_BUILDERS:
            with gr.Tab(label):
                try:
                    meta = builder(store=store, llm=llm) or {}
                except TypeError:
                    meta = builder(store) or {}

                if isinstance(meta, dict) and meta.get("on_load"):
                    on_load_events.extend(meta["on_load"])

        for ev in on_load_events:
            try:
                fn, inputs, outputs = ev
                demo.load(fn=fn, inputs=inputs, outputs=outputs)
            except Exception as e:
                print(f"[app] failed to register on_load event: {e}")

    return demo


app = build_app()

if __name__ == "__main__":
    app.launch(server_name="127.0.0.1", server_port=7860, show_error=True)
