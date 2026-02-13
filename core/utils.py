from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def ensure_list(x: Any) -> List[Any]:
    return x if isinstance(x, list) else []


def clamp01(v: float) -> float:
    try:
        v = float(v)
    except Exception:
        v = 0.0
    return max(0.0, min(1.0, v))


def safe_mean(vals: List[float]) -> Optional[float]:
    good = [v for v in vals if isinstance(v, (int, float))]
    if not good:
        return None
    return sum(good) / len(good)


def last_n(items: List[Dict[str, Any]], n: int = 7) -> List[Dict[str, Any]]:
    return items[-n:] if len(items) > n else items


def fmt_pct(delta: Optional[float]) -> str:
    if delta is None:
        return "n/a"
    sign = "+" if delta >= 0 else ""
    return f"{sign}{delta:.0f}%"
