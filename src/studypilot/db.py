"""SQLite connection helper, schema and small persistence helpers.

Plain sqlite3, no ORM. All timestamps are ISO-8601 UTC strings.
"""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

SCHEMA = """
CREATE TABLE IF NOT EXISTS paths (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    goal TEXT,
    description TEXT,
    source_type TEXT NOT NULL CHECK(source_type IN ('plan_md','goal_ai','goal_template')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS modules (
    id INTEGER PRIMARY KEY,
    path_id INTEGER NOT NULL REFERENCES paths(id) ON DELETE CASCADE,
    position INTEGER NOT NULL,
    title TEXT NOT NULL,
    description TEXT,
    est_minutes INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS lessons (
    id INTEGER PRIMARY KEY,
    module_id INTEGER NOT NULL REFERENCES modules(id) ON DELETE CASCADE,
    path_id INTEGER NOT NULL REFERENCES paths(id) ON DELETE CASCADE,
    position INTEGER NOT NULL,
    title TEXT NOT NULL,
    objective TEXT,
    notes_md TEXT,
    content_md TEXT,
    content_engine TEXT,
    status TEXT NOT NULL DEFAULT 'todo' CHECK(status IN ('todo','in_progress','done')),
    est_minutes INTEGER NOT NULL DEFAULT 20,
    completed_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sources (
    id INTEGER PRIMARY KEY,
    path_id INTEGER NOT NULL REFERENCES paths(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    filename TEXT,
    kind TEXT NOT NULL CHECK(kind IN ('md','txt','paste')),
    content TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS chunks (
    id INTEGER PRIMARY KEY,
    source_id INTEGER NOT NULL REFERENCES sources(id) ON DELETE CASCADE,
    path_id INTEGER NOT NULL REFERENCES paths(id) ON DELETE CASCADE,
    position INTEGER NOT NULL,
    heading TEXT,
    text TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY,
    path_id INTEGER NOT NULL REFERENCES paths(id) ON DELETE CASCADE,
    lesson_id INTEGER REFERENCES lessons(id) ON DELETE SET NULL,
    role TEXT NOT NULL CHECK(role IN ('user','assistant')),
    content TEXT NOT NULL,
    citations_json TEXT NOT NULL DEFAULT '[]',
    engine TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS quizzes (
    id INTEGER PRIMARY KEY,
    lesson_id INTEGER NOT NULL REFERENCES lessons(id) ON DELETE CASCADE,
    path_id INTEGER NOT NULL REFERENCES paths(id) ON DELETE CASCADE,
    questions_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS quiz_attempts (
    id INTEGER PRIMARY KEY,
    quiz_id INTEGER NOT NULL REFERENCES quizzes(id) ON DELETE CASCADE,
    lesson_id INTEGER NOT NULL,
    path_id INTEGER NOT NULL,
    answers_json TEXT NOT NULL,
    score INTEGER NOT NULL,
    total INTEGER NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS reviews (
    lesson_id INTEGER PRIMARY KEY REFERENCES lessons(id) ON DELETE CASCADE,
    path_id INTEGER NOT NULL REFERENCES paths(id) ON DELETE CASCADE,
    due_at TEXT NOT NULL,
    interval_days INTEGER NOT NULL DEFAULT 1,
    ease REAL NOT NULL DEFAULT 2.5,
    repetitions INTEGER NOT NULL DEFAULT 0,
    last_reviewed_at TEXT
);

CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY,
    type TEXT NOT NULL,
    path_id INTEGER,
    lesson_id INTEGER,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_modules_path_id ON modules(path_id);
CREATE INDEX IF NOT EXISTS idx_lessons_path_id ON lessons(path_id);
CREATE INDEX IF NOT EXISTS idx_lessons_module_id ON lessons(module_id);
CREATE INDEX IF NOT EXISTS idx_chunks_path_source ON chunks(path_id, source_id);
CREATE INDEX IF NOT EXISTS idx_messages_path_lesson ON messages(path_id, lesson_id);
CREATE INDEX IF NOT EXISTS idx_events_created_at ON events(created_at);
"""


def utcnow() -> str:
    """Current UTC time as an ISO-8601 seconds-precision string."""
    return datetime.now(UTC).isoformat(timespec="seconds")


def connect(db_path: str) -> sqlite3.Connection:
    """Open a SQLite connection with rows as dict-like objects and FK enforcement."""
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path: str) -> None:
    """Create the database file (and parent directories) and apply the schema."""
    if db_path != ":memory:" and not db_path.startswith("file:"):
        Path(db_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
    conn = connect(db_path)
    try:
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()


def row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    return dict(row) if row is not None else None


def get_setting(conn: sqlite3.Connection, key: str) -> str | None:
    row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row is not None else None


def set_setting(conn: sqlite3.Connection, key: str, value: str) -> None:
    conn.execute(
        "INSERT INTO settings (key, value) VALUES (?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, value),
    )
    conn.commit()


def delete_setting(conn: sqlite3.Connection, key: str) -> None:
    conn.execute("DELETE FROM settings WHERE key = ?", (key,))
    conn.commit()


def insert_plan_draft(
    conn: sqlite3.Connection,
    draft: Any,
    *,
    source_type: str,
    goal: str | None = None,
    now: str | None = None,
) -> int:
    """Persist a PlanDraft-like object (modules -> lessons) and return the path id."""
    now = now or utcnow()
    cur = conn.execute(
        "INSERT INTO paths (title, goal, description, source_type, created_at, updated_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (draft.title, goal, getattr(draft, "description", None), source_type, now, now),
    )
    path_id = int(cur.lastrowid)
    for module_pos, module in enumerate(draft.modules):
        lessons = list(module.lessons)
        module_est = int(getattr(module, "est_minutes", 0) or 0)
        if module_est <= 0:
            module_est = sum(int(lesson.est_minutes) for lesson in lessons)
        cur = conn.execute(
            "INSERT INTO modules (path_id, position, title, description, est_minutes) "
            "VALUES (?, ?, ?, ?, ?)",
            (path_id, module_pos, module.title, getattr(module, "description", None), module_est),
        )
        module_id = int(cur.lastrowid)
        for lesson_pos, lesson in enumerate(lessons):
            conn.execute(
                "INSERT INTO lessons "
                "(module_id, path_id, position, title, objective, notes_md, status, est_minutes, "
                " created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, 'todo', ?, ?, ?)",
                (
                    module_id,
                    path_id,
                    lesson_pos,
                    lesson.title,
                    getattr(lesson, "objective", None),
                    getattr(lesson, "notes_md", None),
                    int(getattr(lesson, "est_minutes", 20) or 20),
                    now,
                    now,
                ),
            )
    conn.commit()
    return path_id
