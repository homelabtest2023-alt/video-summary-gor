"""Project configuration with LM Studio-friendly defaults."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any
from urllib.error import URLError
from urllib.request import Request, urlopen


PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = str((PROJECT_ROOT / "output").resolve())
INPUT_DIR = str((PROJECT_ROOT / "input_video").resolve())

DEFAULT_LM_STUDIO_BASE_URL = "http://127.0.0.1:1234/v1"
DEFAULT_API_KEY = "lm-studio"


def _env_flag(name: str, default: str = "1") -> bool:
    value = os.getenv(name, default)
    return str(value).strip().lower() not in {"0", "false", "no", "off"}


def _normalize_openai_base_url(url: str) -> str:
    """Accept either a host, a `/v1` base URL, or a full endpoint URL."""
    normalized = (url or DEFAULT_LM_STUDIO_BASE_URL).strip().rstrip("/")
    for suffix in (
        "/chat/completions",
        "/responses",
        "/completions",
        "/embeddings",
        "/models",
    ):
        if normalized.endswith(suffix):
            normalized = normalized[: -len(suffix)]
            break
    if not normalized.endswith("/v1"):
        normalized = f"{normalized}/v1"
    return normalized


def _build_endpoint(base_url: str, endpoint: str) -> str:
    return f"{_normalize_openai_base_url(base_url)}/{endpoint.lstrip('/')}"


def _discover_first_model_id(base_url: str, api_key: str) -> str:
    """Best-effort autodiscovery for a running LM Studio server."""
    request = Request(
        _build_endpoint(base_url, "models"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key or DEFAULT_API_KEY}",
        },
    )
    try:
        with urlopen(request, timeout=2) as response:
            payload: dict[str, Any] = json.loads(response.read().decode("utf-8"))
    except (OSError, TimeoutError, ValueError, URLError):
        return ""

    models = payload.get("data")
    if not isinstance(models, list):
        return ""

    for model in models:
        model_id = model.get("id") if isinstance(model, dict) else None
        if isinstance(model_id, str) and model_id.strip():
            return model_id.strip()
    return ""


OPENAI_COMPAT_BASE_URL = _normalize_openai_base_url(
    os.getenv("OPENAI_COMPAT_BASE_URL")
    or os.getenv("LM_STUDIO_BASE_URL")
    or DEFAULT_LM_STUDIO_BASE_URL
)

LLM_API_KEY = os.getenv("LLM_API_KEY") or os.getenv("LM_STUDIO_API_KEY") or DEFAULT_API_KEY
VLM_API_KEY = os.getenv("VLM_API_KEY") or os.getenv("LM_STUDIO_API_KEY") or LLM_API_KEY

LLM_BASE_URL = _normalize_openai_base_url(os.getenv("LLM_API_URL") or OPENAI_COMPAT_BASE_URL)
VLM_BASE_URL = _normalize_openai_base_url(
    os.getenv("VLM_API_BASE_URL") or os.getenv("VLM_API_URL") or OPENAI_COMPAT_BASE_URL
)

_AUTO_MODEL_ID = _discover_first_model_id(OPENAI_COMPAT_BASE_URL, LLM_API_KEY)

LLM_MODEL_TYPE = os.getenv("LLM_MODEL_TYPE") or os.getenv("LM_STUDIO_MODEL") or _AUTO_MODEL_ID
VLM_MODEL_TYPE = (
    os.getenv("VLM_MODEL_TYPE")
    or os.getenv("LM_STUDIO_VLM_MODEL")
    or LLM_MODEL_TYPE
)

LLM_API_URL = LLM_BASE_URL
VLM_API_URL = _build_endpoint(VLM_BASE_URL, "chat/completions")

LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.4"))
VLM_TEMPERATURE = float(os.getenv("VLM_TEMPERATURE", "0.6"))
LLM_TOKEN_COUNTER = int(os.getenv("LLM_TOKEN_COUNTER", "128000"))
VLM_ENABLED = _env_flag("VLM_ENABLED", "1")


os.makedirs(OUTPUT_DIR, exist_ok=True)
