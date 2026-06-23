from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml

CONFIG_DIR = Path(__file__).parent


def _resolve_env_vars(value: Any) -> Any:
    if isinstance(value, str) and value.startswith("${") and value.endswith("}"):
        env_var = value[2:-1]
        return os.environ.get(env_var, "")
    if isinstance(value, dict):
        return {k: _resolve_env_vars(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_resolve_env_vars(v) for v in value]
    return value


def load_yaml(filename: str) -> dict:
    path = CONFIG_DIR / filename
    with open(path) as f:
        data = yaml.safe_load(f) or {}
    return _resolve_env_vars(data)


def load_keywords() -> dict:
    return load_yaml("keywords.yaml")


def load_watchlist() -> dict:
    data = load_yaml("watchlist.yaml")
    profiles = []
    for key, entries in data.items():
        if isinstance(entries, list):
            for entry in entries:
                if isinstance(entry, dict) and "url" in entry:
                    profiles.append(entry)
    return {"profiles": profiles}


def load_settings() -> dict:
    return load_yaml("settings.yaml")


def load_all() -> dict:
    return {
        "keywords": load_keywords(),
        "watchlist": load_watchlist(),
        "settings": load_settings(),
    }
