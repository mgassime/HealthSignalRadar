from __future__ import annotations

from pathlib import Path

APP_NAME = "Health Signal Radar"

# Local-first data directory
DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)

# Storage files
BASELINE_FILE = "baseline_profile.json"
DAILY_FILE = "daily_entries.json"
ENV_FILE = "environment_daily.json"
OUTBREAK_FILE = "outbreak_cache.json"
TRAVEL_FILE = "travel_exposure.json"
BEHAVIOR_FILE = "behavior_signals.json"
LOCATION_FILE = "user_location.json"
KEYWORDS_FILE = "location_keywords.json"

# Domains (expand later)
DOMAINS = ["cardiac", "respiratory", "metabolic"]
