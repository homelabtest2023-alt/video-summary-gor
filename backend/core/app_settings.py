from __future__ import annotations

import json
from typing import Any

from backend.core.runtime_paths import get_runtime_paths


SETTINGS_FILE = get_runtime_paths().data_dir / "app_settings.json"

DEFAULT_APP_SETTINGS = {
    "llm_base_url": "http://127.0.0.1:1234/v1",
    "llm_api_key": "lm-studio",
    "preferred_llm_model": "gemma-4-e4b-it",
    "whisper_backend": "faster-whisper",
    "whisper_device": "auto",
    "whisper_model_size": "medium",
}


def load_app_settings() -> dict[str, Any]:
    if not SETTINGS_FILE.exists():
        return DEFAULT_APP_SETTINGS.copy()

    try:
        payload = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
    except Exception:
        return DEFAULT_APP_SETTINGS.copy()

    settings = DEFAULT_APP_SETTINGS.copy()
    if isinstance(payload, dict):
        settings.update({key: value for key, value in payload.items() if value is not None})
    return settings


def save_app_settings(updates: dict[str, Any]) -> dict[str, Any]:
    current = load_app_settings()
    current.update({key: value for key, value in updates.items() if value is not None})
    SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
    SETTINGS_FILE.write_text(json.dumps(current, ensure_ascii=False, indent=2), encoding="utf-8")
    return current


def mask_api_key(api_key: str | None) -> str:
    if not api_key:
        return ""
    if len(api_key) <= 6:
        return "*" * len(api_key)
    return f"{api_key[:3]}{'*' * max(len(api_key) - 6, 0)}{api_key[-3:]}"
