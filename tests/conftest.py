"""Shared pytest fixtures and fakes (no network access)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from studypilot import db, notebook, planner
from studypilot.api import create_app

SAMPLE_PLAN = """# Piano di prova

Descrizione del percorso di prova.

## Modulo 1

### Lezione uno
Impara il primo concetto con calma. (15 min)

- Punto uno: definizione del concetto.
- Punto due: esempio pratico.

### Lezione due
Impara il secondo concetto in pratica. (25 min)

## Modulo 2

- Prima lezione a elenco con tre parole
- Seconda lezione a elenco con altre parole
"""

SAMPLE_SOURCE = """# SQL per il team ops

## Query di base

Per interrogare i ticket usa SELECT con WHERE e ORDER BY. La query sui ticket aperti
filtra per status e data di creazione.

## JOIN fra tabelle

JOIN collega i ticket ai dipendenti tramite requester_id. Usa LEFT JOIN per trovare
dipendenti senza ticket.

## Concetti di base

Impara il primo concetto con calma: la lezione parte dal significato dei termini e poi
applica un esempio pratico.
"""


class FakeLLM:
    """Minimal fake LLM client for tests: queues complete/complete_json responses."""

    configured = True

    def __init__(self, *, responses=None, json_responses=None, error=None):
        self.responses = list(responses or [])
        self.json_responses = list(json_responses or [])
        self.error = error
        self.calls = []

    def complete(self, messages, **kwargs):
        self.calls.append(("complete", messages, kwargs))
        if self.error is not None:
            raise self.error
        if not self.responses:
            raise AssertionError("No complete() response queued in FakeLLM")
        result = self.responses.pop(0)
        if isinstance(result, Exception):
            raise result
        return result

    def complete_json(self, messages, **kwargs):
        self.calls.append(("complete_json", messages, kwargs))
        if self.error is not None:
            raise self.error
        if not self.json_responses:
            raise AssertionError("No complete_json() response queued in FakeLLM")
        result = self.json_responses.pop(0)
        if isinstance(result, Exception):
            raise result
        return result


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for name in (
        "STUDY_PILOT_BASE_URL",
        "STUDY_PILOT_MODEL",
        "STUDY_PILOT_API_KEY",
        "STUDY_PILOT_DB",
    ):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def conn(tmp_path):
    db_path = tmp_path / "test.db"
    db.init_db(str(db_path))
    connection = db.connect(str(db_path))
    try:
        yield connection
    finally:
        connection.close()


@pytest.fixture
def app(tmp_path):
    return create_app(str(tmp_path / "app.db"))


@pytest.fixture
def client(app):
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def sample_path(conn):
    draft = planner.parse_markdown_plan(SAMPLE_PLAN, fallback_title="Test")
    path_id = db.insert_plan_draft(
        conn,
        draft,
        source_type="plan_md",
        goal="Obiettivo di prova",
        now="2026-12-18T09:00:00+00:00",
    )
    rows = conn.execute(
        "SELECT l.id, l.module_id FROM lessons l JOIN modules m ON m.id = l.module_id "
        "WHERE l.path_id = ? ORDER BY m.position, l.position",
        (path_id,),
    ).fetchall()
    return {
        "path_id": path_id,
        "lesson_ids": [int(row["id"]) for row in rows],
        "module_ids": [int(row["module_id"]) for row in rows],
    }


@pytest.fixture
def sample_source(conn, sample_path):
    source_id = notebook.add_source(
        conn,
        sample_path["path_id"],
        title="SQL per il team ops",
        content=SAMPLE_SOURCE,
        kind="md",
        filename="sql-ops.md",
        created_at="2026-12-18T09:00:00+00:00",
    )
    return {**sample_path, "source_id": source_id}
