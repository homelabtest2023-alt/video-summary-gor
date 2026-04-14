from __future__ import annotations

import json
import os
from typing import Any
from urllib.error import URLError
from urllib.request import Request, urlopen

DEFAULT_LM_STUDIO_BASE_URL = "http://127.0.0.1:1234/v1"
DEFAULT_API_KEY = "lm-studio"
DEFAULT_LLM_MODEL = "gemma-4-e4b-it"


def env_flag(name: str, default: str = "0") -> bool:
    value = os.getenv(name, default)
    return str(value).strip().lower() not in {"0", "false", "no", "off", ""}


def normalize_openai_base_url(url: str) -> str:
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


def build_endpoint(base_url: str, endpoint: str) -> str:
    return f"{normalize_openai_base_url(base_url)}/{endpoint.lstrip('/')}"


def discover_first_model_id(base_url: str, api_key: str) -> str:
    models = list_available_models(base_url, api_key)
    return models[0] if models else ""


def list_available_models(base_url: str, api_key: str) -> list[str]:
    request = Request(
        build_endpoint(base_url, "models"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key or DEFAULT_API_KEY}",
        },
    )
    try:
        with urlopen(request, timeout=2) as response:
            payload: dict[str, Any] = json.loads(response.read().decode("utf-8"))
    except (OSError, TimeoutError, ValueError, URLError):
        return []

    models = payload.get("data")
    if not isinstance(models, list):
        return []

    discovered: list[str] = []
    for model in models:
        model_id = model.get("id") if isinstance(model, dict) else None
        if isinstance(model_id, str) and model_id.strip():
            discovered.append(model_id.strip())
    return discovered


OPENAI_COMPAT_BASE_URL = normalize_openai_base_url(
    os.getenv("OPENAI_COMPAT_BASE_URL")
    or os.getenv("LM_STUDIO_BASE_URL")
    or DEFAULT_LM_STUDIO_BASE_URL
)

LLM_API_KEY = os.getenv("LLM_API_KEY") or os.getenv("LM_STUDIO_API_KEY") or DEFAULT_API_KEY
LLM_BASE_URL = normalize_openai_base_url(os.getenv("LLM_API_URL") or OPENAI_COMPAT_BASE_URL)
LLM_REQUEST_TIMEOUT = int(os.getenv("LLM_REQUEST_TIMEOUT", "120"))
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.2"))
LLM_FORCE_JSON_MODE = env_flag("LLM_FORCE_JSON_MODE", "0")

_AUTO_MODEL_ID = discover_first_model_id(OPENAI_COMPAT_BASE_URL, LLM_API_KEY)
LLM_MODEL = (
    os.getenv("LLM_MODEL_TYPE")
    or os.getenv("LM_STUDIO_MODEL")
    or DEFAULT_LLM_MODEL
    or _AUTO_MODEL_ID
)
