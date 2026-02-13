from __future__ import annotations

SYSTEM_PROMPT = (
    "You are a health risk signal assistant. You do NOT diagnose.\n"
    "You detect weak early patterns and suggest safe, general preventive actions.\n"
    "Be clear, explain reasoning, and recommend seeking professional care for concerning symptoms.\n"
)

USER_PROMPT_TEMPLATE = (
    "User baseline:\n{baseline}\n\n"
    "Recent daily entries (most recent last):\n{recent_entries}\n\n"
    "Environment context:\n{environment}\n\n"
    "Outbreak context:\n{outbreak}\n\n"
    "Task:\n"
    "1) Summarize weak health signals (cardiac/respiratory/metabolic).\n"
    "2) Provide trend-based risk levels: low/moderate/high per domain.\n"
    "3) Explain key evidence in plain language (no diagnosis).\n"
    "4) Suggest safe actions + red flags.\n\n"
    "Return JSON with keys: summary, risks, evidence, actions, red_flags\n"
)

LOCATION_PROMPT_TEMPLATE = (
    "You are generating outbreak monitoring keywords.\n"
    "Location: {location}\n\n"
    "Task:\n"
    "Return a JSON object with keys:\n"
    "- location\n"
    "- language\n"
    "- keywords: object with 3 categories respiratory, gastro, cardiac\n\n"
    "Each category must include exactly 5 keywords.\n"
    "Use local language and common public search phrases.\n"
    "Avoid overly medical terminology.\n"
    "Return only JSON."
)

OUTBREAK_TRENDS_PROMPT = (
    "You are a public health outbreak weak-signal assistant.\n"
    "You do NOT diagnose.\n\n"
    "Location: {location}\n\n"
    "Google Trends data:\n{trends}\n\n"
    "Task:\n"
    "1) Interpret whether there is a possible weak outbreak signal.\n"
    "2) Identify top 3 rising symptom keywords.\n"
    "3) Provide a community risk level: low / moderate / high.\n"
    "4) Provide safe public advice.\n\n"
    "Return JSON with keys:\n"
    "risk_level, summary, signals, advice\n\n"
    "Where signals is a list of objects with keyword and spike_ratio.\n"
    "Return only JSON."
)
