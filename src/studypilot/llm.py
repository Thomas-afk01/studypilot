"""LLM client for any OpenAI-compatible /chat/completions endpoint.

Also hosts ``load_prompt`` for the Italian prompt templates in ``prompts/`` (string.Template
placeholders such as ``$goal``).

The client is injectable: tutor/planner functions accept an optional ``client`` argument
(anything exposing ``configured``, ``complete`` and ``complete_json``). The FastAPI app
accepts ``create_app(..., llm_client=...)`` so tests can pass a fake without network access.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import httpx

PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"

REPAIR_TEMPLATE = (
    "La risposta precedente non era JSON valido: {error}. "
    "Rispondi SOLO con il JSON richiesto."
)


class LLMError(Exception):
    """Generic LLM transport/HTTP/parse failure."""


class LLMNotConfigured(LLMError):
    """Raised when no usable provider configuration is available."""


def load_prompt(name: str) -> str:
    """Read a prompt template from the package ``prompts/`` directory."""
    return (PROMPTS_DIR / name).read_text(encoding="utf-8")


def extract_json_object(text: str) -> dict[str, Any]:
    """Return the first JSON object found in ``text``.

    Handles fenced code blocks and prose around the JSON object. Raises ValueError if no
    valid JSON object is present.
    """
    if not isinstance(text, str) or not text:
        raise ValueError("empty response")
    decoder = json.JSONDecoder()
    for index, char in enumerate(text):
        if char != "{":
            continue
        try:
            value, _end = decoder.raw_decode(text, index)
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            return value
    raise ValueError("no JSON object found")


class LLMClient:
    """Minimal OpenAI-compatible chat completions client (sync, no streaming)."""

    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        model: str = "gpt-4o-mini",
        provider: str | None = None,
        *,
        timeout: float = 60.0,
        transport: httpx.BaseTransport | None = None,
        retry_backoff: float = 0.5,
    ) -> None:
        from .config import derive_provider

        self.base_url = (base_url or "").strip()
        self.api_key = (api_key or "").strip() or None
        self.model = model or "gpt-4o-mini"
        self.provider = provider if provider is not None else derive_provider(self.base_url)
        self.timeout = timeout
        self.transport = transport
        self.retry_backoff = retry_backoff

    @property
    def configured(self) -> bool:
        if not self.base_url:
            return False
        return bool(self.api_key) or self.provider == "ollama"

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key and self.provider != "ollama":
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def complete(
        self,
        messages: list[dict[str, str]],
        *,
        json_mode: bool = False,
        temperature: float = 0.4,
        max_tokens: int = 1200,
    ) -> str:
        """POST /chat/completions and return the assistant message content."""
        if not self.configured:
            raise LLMNotConfigured("AI provider not configured")
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        url = f"{self.base_url.rstrip('/')}/chat/completions"
        client_kwargs: dict[str, Any] = {"timeout": self.timeout, "headers": self._headers()}
        if self.transport is not None:
            client_kwargs["transport"] = self.transport
        last_error: Exception | None = None
        with httpx.Client(**client_kwargs) as http:
            for attempt in range(2):
                try:
                    response = http.post(url, json=payload)
                except httpx.HTTPError as exc:
                    raise LLMError(f"LLM transport error: {exc}") from exc
                if response.status_code in (429,) or response.status_code >= 500:
                    last_error = LLMError(f"LLM HTTP {response.status_code}: {response.text[:300]}")
                    if attempt == 0:
                        if self.retry_backoff > 0:
                            time.sleep(self.retry_backoff)
                        continue
                    raise last_error
                if response.status_code >= 400:
                    raise LLMError(
                        f"LLM HTTP {response.status_code}: {response.text[:300]}"
                    )
                try:
                    data = response.json()
                    content = data["choices"][0]["message"]["content"]
                except (ValueError, KeyError, IndexError, TypeError) as exc:
                    raise LLMError(f"Invalid LLM response payload: {exc}") from exc
                if not isinstance(content, str):
                    raise LLMError("Invalid LLM response: content is not a string")
                return content
        raise last_error or LLMError("LLM request failed")

    def complete_json(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.4,
        max_tokens: int = 1200,
    ) -> dict[str, Any]:
        """Complete in JSON mode, repairing one invalid reply before failing."""
        content = self.complete(
            messages, json_mode=True, temperature=temperature, max_tokens=max_tokens
        )
        try:
            return extract_json_object(content)
        except ValueError as first_error:
            repair = {
                "role": "user",
                "content": REPAIR_TEMPLATE.format(error=str(first_error)),
            }
            repair_messages = [
                *messages,
                {"role": "assistant", "content": content},
                repair,
            ]
            repaired = self.complete(
                repair_messages, json_mode=True, temperature=temperature, max_tokens=max_tokens
            )
            try:
                return extract_json_object(repaired)
            except ValueError as second_error:
                raise LLMError(f"Invalid JSON from LLM after repair: {second_error}") from second_error
