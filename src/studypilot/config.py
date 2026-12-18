"""Settings resolution: local DB settings override environment variables, then defaults.

Resolution order for base_url, model and api_key:
1. ``settings`` table (empty string is treated as unset);
2. environment variables ``STUDY_PILOT_BASE_URL``, ``STUDY_PILOT_MODEL``, ``STUDY_PILOT_API_KEY``;
3. defaults (OpenAI base URL, ``gpt-4o-mini``, no key).

``provider`` is derived from the effective base URL: ``ollama`` for localhost/127.0.0.1 or
port 11434, otherwise ``openai_compatible`` (``None`` when no base URL is set).
"""

from __future__ import annotations

import os
import sqlite3
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse

from . import db

DEFAULT_BASE_URL = "https://api.openai.com/v1"
DEFAULT_MODEL = "gpt-4o-mini"

ENV_VARS = {
    "base_url": "STUDY_PILOT_BASE_URL",
    "model": "STUDY_PILOT_MODEL",
    "api_key": "STUDY_PILOT_API_KEY",
}
DEFAULTS = {
    "base_url": DEFAULT_BASE_URL,
    "model": DEFAULT_MODEL,
    "api_key": None,
}


def resolve_db_path(db_path: str | None = None) -> str:
    """Resolve the SQLite path: explicit argument, STUDY_PILOT_DB env, else ./studypilot.db."""
    if db_path:
        return db_path
    return os.environ.get("STUDY_PILOT_DB") or "./studypilot.db"


def derive_provider(base_url: str | None) -> str | None:
    """Return 'ollama', 'openai_compatible' or None for the given base URL."""
    if not base_url or not base_url.strip():
        return None
    try:
        parsed = urlparse(base_url.strip())
        port = parsed.port
    except ValueError:
        return "openai_compatible"
    host = (parsed.hostname or "").lower()
    if host in ("localhost", "127.0.0.1") or port == 11434:
        return "ollama"
    return "openai_compatible"


@dataclass
class Settings:
    base_url: str
    model: str
    api_key: str | None
    provider: str | None
    configured: bool
    source: str
    env_override: dict[str, bool]


def _clean(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def resolve_settings(conn: sqlite3.Connection) -> Settings:
    """Resolve effective AI settings from DB settings, environment and defaults."""
    values: dict[str, str | None] = {}
    from_db = False
    env_override: dict[str, bool] = {}
    for key, env_name in ENV_VARS.items():
        db_value = _clean(db.get_setting(conn, key))
        env_value = _clean(os.environ.get(env_name))
        env_override[key] = env_value is not None
        if db_value is not None:
            values[key] = db_value
            from_db = True
        elif env_value is not None:
            values[key] = env_value
        else:
            values[key] = DEFAULTS[key]
    if from_db:
        source = "db"
    elif any(env_override.values()):
        source = "env"
    else:
        source = "default"
    base_url = values["base_url"] or ""
    model = values["model"] or DEFAULT_MODEL
    api_key = values["api_key"]
    provider = derive_provider(base_url)
    configured = bool(base_url) and (bool(api_key) or provider == "ollama")
    return Settings(
        base_url=base_url,
        model=model,
        api_key=api_key,
        provider=provider,
        configured=configured,
        source=source,
        env_override=env_override,
    )


def settings_payload(conn: sqlite3.Connection) -> dict[str, Any]:
    """Public settings representation (never exposes the API key)."""
    settings = resolve_settings(conn)
    return {
        "base_url": settings.base_url,
        "model": settings.model,
        "api_key_set": bool(settings.api_key),
        "provider": settings.provider,
        "configured": settings.configured,
        "env_override": settings.env_override,
        "source": settings.source,
    }


def update_settings(conn: sqlite3.Connection, payload: dict[str, Any]) -> None:
    """Apply a PUT /api/settings payload.

    Missing fields are left untouched. For ``api_key``: empty string keeps the current
    value and ``None`` clears the stored key. For ``base_url``/``model``: ``None`` or empty
    string clears the stored value (falling back to environment/default). ``provider`` is
    accepted but ignored because it is always derived from the base URL.
    """
    if "base_url" in payload:
        value = _clean(payload.get("base_url"))
        if value is None:
            db.delete_setting(conn, "base_url")
        else:
            db.set_setting(conn, "base_url", value)
    if "model" in payload:
        value = _clean(payload.get("model"))
        if value is None:
            db.delete_setting(conn, "model")
        else:
            db.set_setting(conn, "model", value)
    if "api_key" in payload:
        raw = payload.get("api_key")
        if raw is None:
            db.delete_setting(conn, "api_key")
        elif str(raw).strip() != "":
            db.set_setting(conn, "api_key", str(raw).strip())
        # empty string: keep the existing value


def make_llm_client(conn: sqlite3.Connection, **kwargs: Any) -> Any:
    """Build an LLMClient from resolved settings (kwargs forwarded to LLMClient)."""
    from .llm import LLMClient

    settings = resolve_settings(conn)
    return LLMClient(
        base_url=settings.base_url,
        api_key=settings.api_key,
        model=settings.model,
        provider=settings.provider,
        **kwargs,
    )
