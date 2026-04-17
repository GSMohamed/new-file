"""
Local persisted user settings.
"""
from __future__ import annotations

import json
import os
from typing import Any, Dict


DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
SETTINGS_FILE = os.path.join(DATA_DIR, "user_settings.json")


def _ensure_data_dir() -> None:
    os.makedirs(DATA_DIR, exist_ok=True)


def _load_payload() -> Dict[str, Any]:
    _ensure_data_dir()
    if not os.path.exists(SETTINGS_FILE):
        return {"users": {}}
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict) and isinstance(data.get("users"), dict):
            return data
    except Exception:
        pass
    return {"users": {}}


def _save_payload(payload: Dict[str, Any]) -> None:
    _ensure_data_dir()
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


def load_user_settings(user_email: str) -> Dict[str, Any]:
    if not user_email:
        return {}
    payload = _load_payload()
    return payload.get("users", {}).get(user_email.strip().lower(), {})


def save_user_settings(user_email: str, settings: Dict[str, Any]) -> bool:
    if not user_email:
        return False
    payload = _load_payload()
    users = payload.setdefault("users", {})
    users[user_email.strip().lower()] = settings or {}
    _save_payload(payload)
    return True
