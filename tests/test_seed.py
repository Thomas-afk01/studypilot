"""Tests for the deterministic --seed-demo seeding."""

from __future__ import annotations

import shutil
from datetime import date
from pathlib import Path

import pytest

from studypilot import db, progress, seed, tutor

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_seed_demo_creates_path_sources_content_and_done_lessons(conn):
    result = seed.seed_demo(conn, today="2026-12-18")
    assert result["created"] is True
    assert result["title"] == "Operations & Payroll Automation"
    assert result["lessons"] == 25
    path_id = result["path_id"]
    path = conn.execute("SELECT * FROM paths WHERE id = ?", (path_id,)).fetchone()
    assert path["title"] == "Operations & Payroll Automation"
    assert path["source_type"] == "plan_md"
    assert path["goal"] == seed.DEMO_GOAL
    assert path["created_at"] == "2026-12-18T09:00:00+00:00"

    lessons = conn.execute(
        "SELECT l.* FROM lessons l JOIN modules m ON m.id = l.module_id "
        "WHERE l.path_id = ? ORDER BY m.position, l.position",
        (path_id,),
    ).fetchall()
    assert len(lessons) == 25
    assert lessons[0]["title"] == "Dove si perde tempo in un team payroll"
    assert lessons[0]["content_engine"] == "template"
    assert "## Obiettivo" in lessons[0]["content_md"]
    assert "## Autoverifica" in lessons[0]["content_md"]
    assert lessons[0]["status"] == "done"
    assert lessons[1]["status"] == "done"
    assert lessons[0]["completed_at"] == "2026-12-16T10:00:00+00:00"
    assert lessons[1]["completed_at"] == "2026-12-17T10:00:00+00:00"
    assert all(lesson["status"] == "todo" for lesson in lessons[2:])

    sources = conn.execute("SELECT * FROM sources WHERE path_id = ? ORDER BY filename", (path_id,)).fetchall()
    assert len(sources) == 3
    filenames = [row["filename"] for row in sources]
    assert filenames == ["payroll-italiano.md", "process-analysis.md", "sql-per-ops.md"]
    assert all(row["kind"] == "md" for row in sources)
    assert sources[0]["title"] == "Payroll italiano — glossario operativo"
    assert sources[1]["title"] == "Process analysis per operations"
    assert sources[2]["title"] == "SQL per analisi operativa — cheatsheet"
    chunks = conn.execute("SELECT COUNT(*) FROM chunks WHERE path_id = ?", (path_id,)).fetchone()[0]
    assert chunks > 0

    event_rows = conn.execute(
        "SELECT type, lesson_id, created_at FROM events WHERE path_id = ? ORDER BY id", (path_id,)
    ).fetchall()
    assert [(row["type"], row["created_at"]) for row in event_rows] == [
        ("lesson_completed", "2026-12-16T10:00:00+00:00"),
        ("lesson_completed", "2026-12-17T10:00:00+00:00"),
    ]
    reviews = conn.execute("SELECT * FROM reviews WHERE path_id = ? ORDER BY lesson_id", (path_id,)).fetchall()
    assert len(reviews) == 2

    dashboard = progress.dashboard(
        conn, path_id, today=date(2026, 12, 18), now="2026-12-18T12:00:00+00:00"
    )
    assert dashboard["progress"]["done"] == 2
    assert dashboard["progress"]["total"] == 25
    assert dashboard["streak"] == {"current": 2, "best": 2, "today_active": False}
    assert dashboard["reviews"]["due"] == 2
    assert dashboard["recent"][0]["label"].startswith("Completata: ")


def test_seed_demo_is_idempotent(conn):
    first = seed.seed_demo(conn, today="2026-12-18")
    second = seed.seed_demo(conn, today="2026-12-20")
    assert first["created"] is True
    assert second == {
        "created": False,
        "path_id": first["path_id"],
        "title": "Operations & Payroll Automation",
    }
    assert conn.execute("SELECT COUNT(*) FROM paths").fetchone()[0] == 1
    assert conn.execute("SELECT COUNT(*) FROM sources").fetchone()[0] == 3
    assert conn.execute("SELECT COUNT(*) FROM lessons").fetchone()[0] == 25


def test_seed_demo_deterministic_given_today(tmp_path):
    snapshots = []
    for name in ("a", "b"):
        db_path = tmp_path / f"{name}.db"
        db.init_db(str(db_path))
        connection = db.connect(str(db_path))
        try:
            seed.seed_demo(connection, today=date(2026, 12, 18))
            lesson_rows = connection.execute(
                "SELECT title, status, completed_at, content_md FROM lessons ORDER BY id"
            ).fetchall()
            source_rows = connection.execute(
                "SELECT title, filename, kind, content, created_at FROM sources ORDER BY id"
            ).fetchall()
            event_rows = connection.execute(
                "SELECT type, lesson_id, created_at FROM events ORDER BY id"
            ).fetchall()
            snapshots.append(
                (
                    [tuple(row) for row in lesson_rows],
                    [tuple(row) for row in source_rows],
                    [tuple(row) for row in event_rows],
                )
            )
        finally:
            connection.close()
    assert snapshots[0] == snapshots[1]


def test_seed_demo_with_custom_repo_root_and_missing_plan(conn, tmp_path):
    with pytest.raises(FileNotFoundError):
        seed.seed_demo(conn, today="2026-12-18", repo_root=tmp_path)
    root = tmp_path / "repo"
    (root / "examples" / "sources").mkdir(parents=True)
    shutil.copy(
        REPO_ROOT / "examples" / "operations-automation-study-plan.md",
        root / "examples" / "operations-automation-study-plan.md",
    )
    (root / "examples" / "sources" / "nota.md").write_text(
        "# Nota di prova\n\nContenuto di prova abbastanza lungo per un chunk.\n", encoding="utf-8"
    )
    result = seed.seed_demo(conn, today="2026-12-18", repo_root=root)
    assert result["created"] is True
    sources = conn.execute("SELECT title, filename FROM sources").fetchall()
    assert [(row["title"], row["filename"]) for row in sources] == [("Nota di prova", "nota.md")]


def test_seed_content_uses_template_even_with_env_ai(conn, monkeypatch):
    monkeypatch.setenv("STUDY_PILOT_BASE_URL", "https://api.openai.com/v1")
    monkeypatch.setenv("STUDY_PILOT_API_KEY", "sk-should-not-be-used")
    result = seed.seed_demo(conn, today="2026-12-18")
    lesson = conn.execute(
        "SELECT content_engine, content_md FROM lessons WHERE path_id = ? ORDER BY id LIMIT 1",
        (result["path_id"],),
    ).fetchone()
    assert lesson["content_engine"] == "template"
    assert tutor.OFFLINE_HEADER not in lesson["content_md"]
