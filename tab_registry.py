from __future__ import annotations

from typing import Callable, List, Tuple, Dict, Any

from tabs.about_tab import build as build_about
from tabs.onboarding_tab import build as build_onboarding
from tabs.daily_checkin_tab import build as build_daily
from tabs.environment_tab import build as build_environment
from tabs.outbreak_tab import build as build_outbreak
from tabs.travel_tab import build as build_travel
from tabs.behavior_tab import build as build_behavior
from tabs.model_tab import build as build_model
from tabs.dashboard_tab import build as build_dashboard
from tabs.settings_tab import build as build_settings

# A list of (tab_label, builder_function)
TAB_BUILDERS: List[Tuple[str, Callable[..., Dict[str, Any]]]] = [
    ("About", build_about),
    ("Onboarding", build_onboarding),
    ("Daily Check-in", build_daily),
    ("Environment", build_environment),
    ("Outbreak / News", build_outbreak),
    ("Travel & Exposure", build_travel),
    ("Behavior", build_behavior),
    ("Model", build_model),
    ("Dashboard", build_dashboard),
    ("Settings", build_settings),
]
