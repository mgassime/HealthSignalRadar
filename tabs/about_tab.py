from __future__ import annotations

import gradio as gr

from core.config import APP_NAME


def build(store, llm=None):
    gr.Markdown(f"## {APP_NAME}")
    gr.Markdown(
        """
**Goal:** Detect weak early health risk signals from everyday self-reported inputs (not medical records).

**Focus domains:** Cardiac, Respiratory, Metabolic.

**Safety:** This tool does not diagnose. If you have severe or worsening symptoms, seek professional care.

**Data:** Local-first JSON storage. You control what you enter and what permissions you enable.
"""
    )
    return {}
