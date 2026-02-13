from __future__ import annotations

import json
from typing import Any, Dict

from .config import BASELINE_FILE, DAILY_FILE, ENV_FILE, OUTBREAK_FILE
from .model_client import call_model
from .prompts import USER_PROMPT_TEMPLATE, LOCATION_PROMPT_TEMPLATE
from .utils import ensure_list, last_n


def build_context_snapshot(store) -> Dict[str, Any]:
    baseline = store.load_json(BASELINE_FILE, {})
    daily = ensure_list(store.load_json(DAILY_FILE, []))
    env = ensure_list(store.load_json(ENV_FILE, []))
    outbreak = store.load_json(OUTBREAK_FILE, {})

    return {
        "baseline": baseline,
        "recent_entries": last_n(daily, 7),
        "environment": last_n(env, 7),
        "outbreak": outbreak,
    }


def run_inference_snapshot(store) -> Dict[str, Any]:
    s = build_context_snapshot(store)

    prompt = USER_PROMPT_TEMPLATE.format(
        baseline=json.dumps(s["baseline"], ensure_ascii=False, indent=2),
        recent_entries=json.dumps(s["recent_entries"], ensure_ascii=False, indent=2),
        environment=json.dumps(s["environment"], ensure_ascii=False, indent=2),
        outbreak=json.dumps(s["outbreak"], ensure_ascii=False, indent=2),
    )

    raw = call_model(prompt)

    try:
        return json.loads(raw)
    except Exception:
        return {"raw": raw}


def generate_location_keyword_pack(location: str) -> Dict[str, Any]:
    prompt = LOCATION_PROMPT_TEMPLATE.format(location=location)
    raw = call_model(prompt)
    try:
        return json.loads(raw)
    except Exception:
        return {"error": "Model returned invalid JSON", "raw": raw[:2000]}
