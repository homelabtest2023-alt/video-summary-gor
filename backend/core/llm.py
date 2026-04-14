from __future__ import annotations

import json
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from backend.core import settings


def _message_content_to_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for item in content:
            if not isinstance(item, dict):
                continue
            text = item.get("text")
            if isinstance(text, str):
                parts.append(text)
        return "\n".join(part for part in parts if part)
    return ""


class OpenAICompatibleLLMClient:
    def __init__(
        self,
        model: str | None = None,
        base_url: str | None = None,
        api_key: str | None = None,
    ):
        resolved_model = (model or settings.LLM_MODEL or "").strip()
        if not resolved_model:
            raise ValueError(
                "No LLM model is configured. Set LLM_MODEL_TYPE or LM_STUDIO_MODEL, "
                "or start LM Studio with a loaded model."
            )
        self.api_url = settings.build_endpoint(base_url or settings.LLM_BASE_URL, "chat/completions")
        self.api_key = api_key or settings.LLM_API_KEY
        self.model = resolved_model
        self.temperature = settings.LLM_TEMPERATURE
        self.timeout = settings.LLM_REQUEST_TIMEOUT

    def chat(self, prompt: str, system_message: str) -> str:
        payload: dict[str, Any] = {
            "model": self.model,
            "temperature": self.temperature,
            "messages": [
                {"role": "system", "content": system_message},
                {"role": "user", "content": prompt},
            ],
        }
        if settings.LLM_FORCE_JSON_MODE:
            payload["response_format"] = {"type": "json_object"}

        request = Request(
            self.api_url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )

        try:
            with urlopen(request, timeout=self.timeout) as response:
                raw_payload: dict[str, Any] = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            body = exc.read().decode("utf-8", errors="ignore")
            raise RuntimeError(f"LLM request failed with HTTP {exc.code}: {body}") from exc
        except (OSError, TimeoutError, URLError) as exc:
            raise RuntimeError(f"LLM request failed: {exc}") from exc

        choices = raw_payload.get("choices")
        if not isinstance(choices, list) or not choices:
            raise RuntimeError("LLM response did not include any choices")

        message = choices[0].get("message", {})
        content = _message_content_to_text(message.get("content"))
        if not content.strip():
            raise RuntimeError("LLM response content was empty")
        return content.strip()
