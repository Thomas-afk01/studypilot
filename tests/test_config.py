"""Tests for settings resolution (DB settings > env > defaults) and DB helpers."""

from __future__ import annotations

import pytest

from studypilot import config, db


def test_defaults_when_no_env_and_no_db(conn):
    settings = config.resolve_settings(conn)
    assert settings.base_url == config.DEFAULT_BASE_URL
    assert settings.model == "gpt-4o-mini"
    assert settings.api_key is None
    assert settings.provider == "openai_compatible"
    assert settings.configured is False
    assert settings.source == "default"
    assert settings.env_override == {"base_url": False, "model": False, "api_key": False}


def test_env_variables_resolve_and_configure(conn, monkeypatch):
    monkeypatch.setenv("STUDY_PILOT_BASE_URL", "https://openrouter.ai/api/v1")
    monkeypatch.setenv("STUDY_PILOT_MODEL", "llama-3")
    monkeypatch.setenv("STUDY_PILOT_API_KEY", "sk-env")
    settings = config.resolve_settings(conn)
    assert settings.base_url == "https://openrouter.ai/api/v1"
    assert settings.model == "llama-3"
    assert settings.api_key == "sk-env"
    assert settings.provider == "openai_compatible"
    assert settings.configured is True
    assert settings.source == "env"
    assert settings.env_override["api_key"] is True


def test_ollama_env_needs_no_key(conn, monkeypatch):
    monkeypatch.setenv("STUDY_PILOT_BASE_URL", "http://localhost:11434/v1")
    settings = config.resolve_settings(conn)
    assert settings.provider == "ollama"
    assert settings.configured is True


def test_ollama_detected_for_127_0_0_1_and_port(conn, monkeypatch):
    monkeypatch.setenv("STUDY_PILOT_BASE_URL", "http://127.0.0.1:9000/v1")
    assert config.resolve_settings(conn).provider == "ollama"
    monkeypatch.setenv("STUDY_PILOT_BASE_URL", "http://gpu-box.local:11434/v1")
    assert config.resolve_settings(conn).provider == "ollama"


def test_db_settings_override_env_and_empty_db_value_falls_back(conn, monkeypatch):
    monkeypatch.setenv("STUDY_PILOT_MODEL", "env-model")
    db.set_setting(conn, "model", "db-model")
    settings = config.resolve_settings(conn)
    assert settings.model == "db-model"
    assert settings.source == "db"
    db.set_setting(conn, "model", "")
    settings = config.resolve_settings(conn)
    assert settings.model == "env-model"
    assert settings.source == "env"


def test_update_settings_semantics(conn):
    config.update_settings(
        conn,
        {
            "base_url": "http://localhost:11434/v1",
            "model": "llama3.1",
            "api_key": "sk-1",
            "provider": "ignored",
        },
    )
    payload = config.settings_payload(conn)
    assert payload["base_url"] == "http://localhost:11434/v1"
    assert payload["model"] == "llama3.1"
    assert payload["api_key_set"] is True
    assert payload["provider"] == "ollama"
    assert payload["configured"] is True
    assert payload["source"] == "db"
    assert "api_key" not in payload
    # Empty api_key keeps the current key.
    config.update_settings(conn, {"api_key": ""})
    assert config.settings_payload(conn)["api_key_set"] is True
    # None clears the key.
    config.update_settings(conn, {"api_key": None})
    assert config.settings_payload(conn)["api_key_set"] is False
    assert db.get_setting(conn, "api_key") is None
    # Clearing base_url/model removes DB overrides and falls back to defaults.
    config.update_settings(conn, {"base_url": None, "model": ""})
    payload = config.settings_payload(conn)
    assert payload["base_url"] == config.DEFAULT_BASE_URL
    assert payload["model"] == config.DEFAULT_MODEL
    assert payload["source"] == "default"
    # Missing fields leave settings untouched.
    config.update_settings(conn, {"model": "custom"})
    config.update_settings(conn, {})
    assert config.settings_payload(conn)["model"] == "custom"


def test_settings_payload_for_env_key(conn, monkeypatch):
    monkeypatch.setenv("STUDY_PILOT_API_KEY", "sk-secret")
    payload = config.settings_payload(conn)
    assert payload["api_key_set"] is True
    assert payload["configured"] is True
    assert payload["source"] == "env"
    assert "sk-secret" not in str(payload)


def test_make_llm_client_from_settings(conn):
    db.set_setting(conn, "base_url", "http://localhost:11434/v1")
    db.set_setting(conn, "model", "llama3")
    client = config.make_llm_client(conn)
    assert client.base_url == "http://localhost:11434/v1"
    assert client.model == "llama3"
    assert client.provider == "ollama"
    assert client.configured is True


def test_resolve_db_path(monkeypatch):
    monkeypatch.delenv("STUDY_PILOT_DB", raising=False)
    assert config.resolve_db_path("/tmp/x.db") == "/tmp/x.db"
    assert config.resolve_db_path() == "./studypilot.db"
    monkeypatch.setenv("STUDY_PILOT_DB", "/tmp/env.db")
    assert config.resolve_db_path() == "/tmp/env.db"
    assert config.resolve_db_path("/tmp/arg.db") == "/tmp/arg.db"


def test_init_db_creates_parent_dirs_and_schema(tmp_path):
    db_path = tmp_path / "nested" / "dir" / "study.db"
    db.init_db(str(db_path))
    assert db_path.is_file()
    connection = db.connect(str(db_path))
    try:
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }
        assert {
            "paths",
            "modules",
            "lessons",
            "sources",
            "chunks",
            "messages",
            "quizzes",
            "quiz_attempts",
            "reviews",
            "events",
            "settings",
        } <= tables
        # Foreign keys are enabled.
        connection.execute(
            "INSERT INTO paths (id, title, source_type, created_at, updated_at) "
            "VALUES (1, 't', 'plan_md', 'now', 'now')"
        )
        with pytest.raises(Exception) as excinfo:
            connection.execute("INSERT INTO modules (path_id, position, title) VALUES (999, 0, 'bad')")
        assert "FOREIGN KEY" in str(excinfo.value).upper()
    finally:
        connection.close()


def test_insert_plan_draft_persists_modules_and_lessons(conn):
    from studypilot import planner

    draft = planner.parse_markdown_plan(
        "# Piano\n\n## Modulo\n\n### Lezione uno\nObiettivo. (10 min)\n", fallback_title=None
    )
    path_id = db.insert_plan_draft(
        conn, draft, source_type="plan_md", goal="g", now="2026-12-18T09:00:00+00:00"
    )
    path = conn.execute("SELECT * FROM paths WHERE id = ?", (path_id,)).fetchone()
    assert path["title"] == "Piano"
    assert path["source_type"] == "plan_md"
    assert path["goal"] == "g"
    assert path["created_at"] == "2026-12-18T09:00:00+00:00"
    modules = conn.execute("SELECT * FROM modules WHERE path_id = ?", (path_id,)).fetchall()
    assert len(modules) == 1
    lessons = conn.execute("SELECT * FROM lessons WHERE path_id = ?", (path_id,)).fetchall()
    assert len(lessons) == 1
    assert lessons[0]["status"] == "todo"
    assert lessons[0]["est_minutes"] == 10
    assert lessons[0]["module_id"] == modules[0]["id"]
