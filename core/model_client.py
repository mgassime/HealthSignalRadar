from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any, Dict, Optional

import requests

from .prompts import SYSTEM_PROMPT


# Provider selection
MODEL_PROVIDER = os.getenv("HS_MODEL_PROVIDER", "auto").strip().lower()
# options: "auto", "openai", "gemini", "groq", "ollama", "placeholder"
MODEL_NAME = os.getenv("HS_MODEL_NAME", "").strip()  # optional override

# Default models per provider
DEFAULT_MODELS: Dict[str, str] = {
    "openai": os.getenv("HS_OPENAI_MODEL", "gpt-4o-mini"),
    "gemini": os.getenv("HS_GEMINI_MODEL", "gemini-2.5-flash-lite"),
    "groq": os.getenv("HS_GROQ_MODEL", "llama-3.1-8b-instant"),
    "ollama": os.getenv("HS_OLLAMA_MODEL", "llama3"),
    "placeholder": "placeholder",
}

# Provider priority for MODEL_PROVIDER="auto"
PROVIDER_PRIORITY = ["ollama", "openai", "gemini", "groq", "placeholder"]



@dataclass
class LLMResponse:
    provider: str
    model: str
    text: str
    raw: Any = None
    error: Optional[str] = None


def _json_dumps(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False)


def _call_openai(prompt: str, model: str, system_prompt: str) -> LLMResponse:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return LLMResponse(provider="openai", model=model, text="", error="Missing OPENAI_API_KEY")

    url = "https://api.openai.com/v1/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.2,
    }

    try:
        r = requests.post(url, headers=headers, json=payload, timeout=45)
        if r.status_code >= 400:
            return LLMResponse(provider="openai", model=model, text="", raw=r.text, error=f"HTTP {r.status_code}")
        data = r.json()
        text = (data.get("choices") or [{}])[0].get("message", {}).get("content", "") or ""
        return LLMResponse(provider="openai", model=model, text=text, raw=data)
    except Exception as e:
        return LLMResponse(provider="openai", model=model, text="", error=str(e))


def _call_gemini(prompt: str, model: str, system_prompt: str) -> LLMResponse:
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        return LLMResponse(provider="gemini", model=model, text="", error="Missing GEMINI_API_KEY/GOOGLE_API_KEY")

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"

    payload = {
        "contents": [
            {"role": "user", "parts": [{"text": system_prompt + "\n\n" + prompt}]}
        ],
        "generationConfig": {"temperature": 0.2},
    }

    try:
        r = requests.post(url, json=payload, timeout=45)
        if r.status_code >= 400:
            return LLMResponse(provider="gemini", model=model, text="", raw=r.text, error=f"HTTP {r.status_code}")
        data = r.json()
        # candidates[0].content.parts[0].text
        candidates = data.get("candidates") or []
        text = ""
        if candidates:
            content = (candidates[0] or {}).get("content") or {}
            parts = content.get("parts") or []
            if parts:
                text = (parts[0] or {}).get("text") or ""
        return LLMResponse(provider="gemini", model=model, text=text, raw=data)
    except Exception as e:
        return LLMResponse(provider="gemini", model=model, text="", error=str(e))


def _call_groq(prompt: str, model: str, system_prompt: str) -> LLMResponse:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return LLMResponse(provider="groq", model=model, text="", error="Missing GROQ_API_KEY")

    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.2,
    }

    try:
        r = requests.post(url, headers=headers, json=payload, timeout=45)
        if r.status_code >= 400:
            return LLMResponse(provider="groq", model=model, text="", raw=r.text, error=f"HTTP {r.status_code}")
        data = r.json()
        text = (data.get("choices") or [{}])[0].get("message", {}).get("content", "") or ""
        return LLMResponse(provider="groq", model=model, text=text, raw=data)
    except Exception as e:
        return LLMResponse(provider="groq", model=model, text="", error=str(e))


def _call_ollama(prompt: str, model: str, system_prompt: str) -> LLMResponse:
    base = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
    url = base + "/api/generate"

    payload = {
        "model": model,
        "prompt": system_prompt + "\n\n" + prompt,
        "stream": False,
    }

    try:
        r = requests.post(url, json=payload, timeout=45)
        if r.status_code >= 400:
            return LLMResponse(provider="ollama", model=model, text="", raw=r.text, error=f"HTTP {r.status_code}")
        data = r.json()
        text = data.get("response", "") or ""
        return LLMResponse(provider="ollama", model=model, text=text, raw=data)
    except Exception as e:
        return LLMResponse(provider="ollama", model=model, text="", error=str(e))


def _call_placeholder(prompt: str, model: str, system_prompt: str) -> LLMResponse:
    # Simple safe response: return a well-formed JSON stub.
    stub = {
        "summary": "Model is not configured. Showing a safe placeholder output.",
        "risks": {"cardiac": "unknown", "respiratory": "unknown", "metabolic": "unknown"},
        "evidence": ["No AI provider available (missing keys / offline)."],
        "actions": [
            "Continue logging daily entries for 7+ days.",
            "If you feel unwell or symptoms worsen, seek medical advice.",
        ],
        "red_flags": [
            "Chest pain, severe breathlessness, fainting, high fever, severe dehydration, or sudden weakness.",
        ],
        "_debug": {"provider": "placeholder"},
    }
    return LLMResponse(provider="placeholder", model=model, text=_json_dumps(stub), raw=stub)


CALLERS = {
    "openai": _call_openai,
    "gemini": _call_gemini,
    "groq": _call_groq,
    "ollama": _call_ollama,
    "placeholder": _call_placeholder,
}


def _provider_candidates() -> list[str]:
    if MODEL_PROVIDER and MODEL_PROVIDER != "auto":
        return [MODEL_PROVIDER]
    return PROVIDER_PRIORITY


def _provider_enabled(name: str) -> bool:
    # auto-enable based on presence of keys; ollama is "best-effort"
    if name == "openai":
        return bool(os.getenv("OPENAI_API_KEY"))
    if name == "gemini":
        return bool(os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"))
    if name == "groq":
        return bool(os.getenv("GROQ_API_KEY"))
    if name == "ollama":
        return True
    if name == "placeholder":
        return True
    return False


def call_model(prompt: str, system_prompt: str = SYSTEM_PROMPT) -> str:
    """
    Returns text from the first working provider. In auto mode, tries:
    OpenAI -> Gemini -> Groq -> Ollama -> Placeholder
    """
    last_error: Optional[str] = None

    for provider in _provider_candidates():
        if provider not in CALLERS:
            last_error = f"Unknown provider: {provider}"
            continue
        if not _provider_enabled(provider):
            continue

        model = MODEL_NAME or DEFAULT_MODELS.get(provider, "unknown")
        resp = CALLERS[provider](prompt, model=model, system_prompt=system_prompt)
        if resp.error:
            last_error = f"{provider}: {resp.error}"
            continue
        if (resp.text or "").strip():
            return resp.text

    # Always return JSON-ish error text so the UI can show it.
    return _json_dumps({"error": f"All providers failed. Last error: {last_error}"})
