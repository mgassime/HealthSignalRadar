from __future__ import annotations

import gradio as gr

from core.config import BASELINE_FILE, DAILY_FILE, ENV_FILE, OUTBREAK_FILE, DOMAINS
from core.logic import (
    normalize_daily_entry,
    compute_risk_scores,
    compute_trend_vs_baseline,
    risk_level,
)
from core.utils import ensure_list, fmt_pct, last_n


def build(store, llm=None):
    gr.Markdown("## Dashboard (MVP)")
    gr.Markdown("View recent entries, computed risk scores, and basic explanations. Expand later with charts.")

    refresh_btn = gr.Button("Refresh dashboard", variant="secondary")
    dashboard_md = gr.Markdown()
    recent_daily = gr.JSON(label="Recent daily entries")
    recent_env = gr.JSON(label="Recent environment records")
    outbreak_json = gr.JSON(label="Outbreak context (cached)")

    def refresh_dashboard_handler():
        baseline = store.load_json(BASELINE_FILE, {})
        daily = ensure_list(store.load_json(DAILY_FILE, []))
        env = ensure_list(store.load_json(ENV_FILE, []))
        outbreak = store.load_json(OUTBREAK_FILE, {})

        norm = [normalize_daily_entry(d) for d in daily]
        scores = compute_risk_scores(norm) if norm else {d: 0.0 for d in DOMAINS}
        trend = compute_trend_vs_baseline(baseline, scores)

        lines = []
        lines.append("### Current Snapshot")
        lines.append(f"- Baseline saved: **{'yes' if bool(baseline) else 'no'}**")
        lines.append(f"- Daily entries: **{len(daily)}** | Environment records: **{len(env)}**")

        lines.append("\n### Risk scores (last 7 days, MVP heuristic)")
        for d in DOMAINS:
            lines.append(
                f"- **{d.title()}**: **{risk_level(scores[d])}** "
                f"({scores[d]:.0f}/100), trend Δ {fmt_pct(trend[d]['delta_pct'])}"
            )

        lines.append("\n### Notes")
        lines.append("- Add more days of data to improve signal detection.")
        lines.append("- Connect real APIs for weather/AQI and outbreak feeds for full functionality.")

        return "\n".join(lines), last_n(daily, 14), last_n(env, 14), outbreak

    refresh_btn.click(fn=refresh_dashboard_handler, inputs=[], outputs=[dashboard_md, recent_daily, recent_env, outbreak_json])

    return {"on_load": [(refresh_dashboard_handler, [], [dashboard_md, recent_daily, recent_env, outbreak_json])]}
