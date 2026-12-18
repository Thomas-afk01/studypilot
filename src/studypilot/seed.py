"""Deterministic demo seeding (--seed-demo).

Creates the "Operations & Payroll Automation" path from ``examples/operations-automation-study-plan.md``,
attaches every ``examples/sources/*.md`` file as a notebook source, generates template
lesson content for the first lesson and completes the first two lessons on ``today - 2``
and ``today - 1`` so the dashboard has activity, a streak and due reviews.
"""

from __future__ import annotations

import sqlite3
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path

from . import db, llm, notebook, planner, progress, tutor

REPO_ROOT = Path(__file__).resolve().parents[2]
DEMO_TITLE = "Operations & Payroll Automation"
PLAN_REL = Path("examples") / "operations-automation-study-plan.md"
SOURCES_REL = Path("examples") / "sources"
DEMO_GOAL = "Imparare a progettare automazioni e strumenti interni per team payroll e operations"


def _coerce_today(today: date | datetime | str | None) -> date:
    if today is None:
        return datetime.now(progress.ROME).date()
    if isinstance(today, datetime):
        if today.tzinfo is not None:
            return today.astimezone(progress.ROME).date()
        return today.date()
    if isinstance(today, date):
        return today
    if isinstance(today, str):
        return date.fromisoformat(today)
    raise ValueError("Invalid today value")


def _source_title(content: str, fallback: str) -> str:
    for line in content.splitlines():
        if line.startswith("# "):
            title = line[2:].strip()
            if title:
                return title
    return fallback


def seed_demo(
    conn: sqlite3.Connection,
    *,
    today: date | datetime | str | None = None,
    repo_root: str | Path | None = None,
) -> dict:
    """Seed the demo path idempotently; returns {created, path_id, title, lessons?}."""
    root = Path(repo_root) if repo_root is not None else REPO_ROOT
    plan_path = root / PLAN_REL
    if not plan_path.is_file():
        raise FileNotFoundError(f"Demo plan not found: {plan_path}")
    existing = conn.execute(
        "SELECT id FROM paths WHERE title = ? ORDER BY id LIMIT 1", (DEMO_TITLE,)
    ).fetchone()
    if existing is not None:
        return {"created": False, "path_id": int(existing["id"]), "title": DEMO_TITLE}

    today_date = _coerce_today(today)
    base_dt = datetime.combine(today_date, time(9, 0), tzinfo=UTC)
    base_iso = base_dt.isoformat(timespec="seconds")

    markdown = plan_path.read_text(encoding="utf-8")
    draft = planner.parse_markdown_plan(markdown, fallback_title=DEMO_TITLE)
    draft.title = DEMO_TITLE
    path_id = db.insert_plan_draft(
        conn, draft, source_type="plan_md", goal=DEMO_GOAL, now=base_iso
    )

    sources_dir = root / SOURCES_REL
    if sources_dir.is_dir():
        for source_path in sorted(sources_dir.glob("*.md")):
            content = source_path.read_text(encoding="utf-8")
            notebook.add_source(
                conn,
                path_id,
                title=_source_title(content, source_path.stem),
                content=content,
                kind="md",
                filename=source_path.name,
                created_at=base_iso,
            )

    lesson_rows = conn.execute(
        "SELECT l.id FROM lessons l JOIN modules m ON m.id = l.module_id "
        "WHERE l.path_id = ? ORDER BY m.position, l.position, l.id",
        (path_id,),
    ).fetchall()
    lesson_ids = [int(row["id"]) for row in lesson_rows]
    if lesson_ids:
        offline_client = llm.LLMClient(base_url="", api_key=None, model="")
        tutor.generate_lesson_content(
            conn, lesson_ids[0], force=True, client=offline_client, now=base_iso
        )
    completion_days = [today_date - timedelta(days=2), today_date - timedelta(days=1)]
    for lesson_id, day in zip(lesson_ids[:2], completion_days, strict=False):
        timestamp = datetime.combine(day, time(10, 0), tzinfo=UTC)
        progress.set_lesson_status(
            conn, lesson_id, "done", now=timestamp.isoformat(timespec="seconds")
        )
    return {
        "created": True,
        "path_id": path_id,
        "title": DEMO_TITLE,
        "lessons": len(lesson_ids),
    }
