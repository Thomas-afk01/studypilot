"""Progress, events, streak, dashboard metrics and SM-2-lite spaced reviews."""

from __future__ import annotations

import sqlite3
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from . import db

ROME = ZoneInfo("Europe/Rome")
VALID_STATUSES = ("todo", "in_progress", "done")


def parse_dt(value: str | datetime | None) -> datetime | None:
    """Parse an ISO timestamp into an aware UTC datetime."""
    if value is None:
        return None
    if isinstance(value, datetime):
        dt = value
    elif isinstance(value, date):
        dt = datetime(value.year, value.month, value.day, tzinfo=UTC)
    else:
        try:
            dt = datetime.fromisoformat(str(value))
        except ValueError:
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def to_iso(dt: datetime) -> str:
    return dt.astimezone(UTC).isoformat(timespec="seconds")


def _coerce_today(today: date | datetime | str | None) -> date:
    if today is None:
        return datetime.now(ROME).date()
    if isinstance(today, datetime):
        if today.tzinfo is not None:
            return today.astimezone(ROME).date()
        return today.date()
    if isinstance(today, date):
        return today
    if isinstance(today, str):
        return date.fromisoformat(today)
    raise ValueError("Invalid today value")


def add_event(
    conn: sqlite3.Connection,
    event_type: str,
    *,
    path_id: int | None = None,
    lesson_id: int | None = None,
    created_at: str | None = None,
) -> None:
    conn.execute(
        "INSERT INTO events (type, path_id, lesson_id, created_at) VALUES (?, ?, ?, ?)",
        (event_type, path_id, lesson_id, created_at or db.utcnow()),
    )


def lesson_summary_from_row(row: sqlite3.Row | dict) -> dict:
    data = dict(row)
    return {
        "id": data["id"],
        "path_id": data["path_id"],
        "module_id": data["module_id"],
        "position": data["position"],
        "title": data["title"],
        "objective": data.get("objective"),
        "status": data["status"],
        "est_minutes": data["est_minutes"],
        "completed_at": data.get("completed_at"),
    }


def get_lesson_row(conn: sqlite3.Connection, lesson_id: int) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM lessons WHERE id = ?", (lesson_id,)).fetchone()
    if row is None:
        raise KeyError(f"Lesson {lesson_id} not found")
    return row


def path_progress(conn: sqlite3.Connection, path_id: int) -> dict:
    row = conn.execute(
        "SELECT COUNT(*) AS total, "
        "COALESCE(SUM(CASE WHEN status = 'done' THEN 1 ELSE 0 END), 0) AS done, "
        "COALESCE(SUM(est_minutes), 0) AS est_minutes, "
        "COALESCE(SUM(CASE WHEN status = 'done' THEN est_minutes ELSE 0 END), 0) AS minutes_done "
        "FROM lessons WHERE path_id = ?",
        (path_id,),
    ).fetchone()
    total = int(row["total"])
    done = int(row["done"])
    pct = round(100 * done / total) if total else 0
    return {
        "done": done,
        "total": total,
        "pct": pct,
        "est_minutes": int(row["est_minutes"]),
        "minutes_done": int(row["minutes_done"]),
    }


def _ensure_path(conn: sqlite3.Connection, path_id: int) -> None:
    row = conn.execute("SELECT id FROM paths WHERE id = ?", (path_id,)).fetchone()
    if row is None:
        raise KeyError(f"Path {path_id} not found")


def set_lesson_status(
    conn: sqlite3.Connection,
    lesson_id: int,
    status: str,
    *,
    now: str | None = None,
) -> dict:
    """Change lesson status and apply completion/reopen side effects."""
    if status not in VALID_STATUSES:
        raise ValueError(f"Invalid status: {status}")
    row = get_lesson_row(conn, lesson_id)
    previous = row["status"]
    path_id = int(row["path_id"])
    now_iso = now or db.utcnow()
    if status == previous:
        return lesson_summary_from_row(row)
    if status == "done":
        conn.execute(
            "UPDATE lessons SET status = 'done', completed_at = ?, updated_at = ? WHERE id = ?",
            (now_iso, now_iso, lesson_id),
        )
        add_event(conn, "lesson_completed", path_id=path_id, lesson_id=lesson_id, created_at=now_iso)
        now_dt = parse_dt(now_iso) or datetime.now(UTC)
        due_at = to_iso(now_dt + timedelta(days=1))
        conn.execute(
            "INSERT INTO reviews (lesson_id, path_id, due_at, interval_days, ease, repetitions, "
            "last_reviewed_at) VALUES (?, ?, ?, 1, 2.5, 0, NULL) "
            "ON CONFLICT(lesson_id) DO UPDATE SET path_id = excluded.path_id, "
            "due_at = excluded.due_at, interval_days = 1, ease = 2.5, repetitions = 0, "
            "last_reviewed_at = NULL",
            (lesson_id, path_id, due_at),
        )
    elif previous == "done":
        # Reopening a completed lesson: clear completion, drop scheduled review, log event.
        conn.execute(
            "UPDATE lessons SET status = ?, completed_at = NULL, updated_at = ? WHERE id = ?",
            (status, now_iso, lesson_id),
        )
        conn.execute("DELETE FROM reviews WHERE lesson_id = ?", (lesson_id,))
        add_event(
            conn, "lesson_reopened", path_id=path_id, lesson_id=lesson_id, created_at=now_iso
        )
    else:
        conn.execute(
            "UPDATE lessons SET status = ?, updated_at = ? WHERE id = ?",
            (status, now_iso, lesson_id),
        )
    conn.commit()
    return lesson_summary_from_row(get_lesson_row(conn, lesson_id))


def _ordered_lessons(conn: sqlite3.Connection, path_id: int, where: str = "") -> list[sqlite3.Row]:
    sql = (
        "SELECT l.* FROM lessons l JOIN modules m ON m.id = l.module_id "
        "WHERE l.path_id = ?"
    )
    if where:
        sql += f" AND {where}"
    sql += " ORDER BY m.position, l.position, l.id"
    return conn.execute(sql, (path_id,)).fetchall()


def _due_review_rows(
    conn: sqlite3.Connection, path_id: int, now_dt: datetime
) -> list[sqlite3.Row]:
    rows = conn.execute(
        "SELECT l.id, l.path_id, l.module_id, l.position, l.title, l.status, l.objective, "
        "l.est_minutes, l.completed_at, r.lesson_id, r.due_at, r.interval_days "
        "FROM reviews r JOIN lessons l ON l.id = r.lesson_id "
        "JOIN modules m ON m.id = l.module_id "
        "WHERE r.path_id = ? ORDER BY m.position, l.position, r.lesson_id",
        (path_id,),
    ).fetchall()
    due = []
    for row in rows:
        due_dt = parse_dt(row["due_at"])
        if due_dt is not None and due_dt <= now_dt:
            due.append(row)
    due.sort(key=lambda row: (parse_dt(row["due_at"]), row["position"]))
    return due


def next_lesson(
    conn: sqlite3.Connection, path_id: int, *, now: str | None = None
) -> dict:
    """Return {lesson, reason, review_due_count} following the contract priority."""
    _ensure_path(conn, path_id)
    now_dt = parse_dt(now) or datetime.now(UTC)
    due = _due_review_rows(conn, path_id, now_dt)
    in_progress = _ordered_lessons(conn, path_id, "l.status = 'in_progress'")
    if in_progress:
        lesson = lesson_summary_from_row(in_progress[0])
        reason = "in_progress"
    elif due:
        lesson = lesson_summary_from_row(due[0])
        reason = "review_due"
    else:
        todos = _ordered_lessons(conn, path_id, "l.status = 'todo'")
        if todos:
            lesson = lesson_summary_from_row(todos[0])
            reason = "next_todo"
        else:
            lesson = None
            reason = "all_done"
    return {"lesson": lesson, "reason": reason, "review_due_count": len(due)}


# --- SM-2 lite ---------------------------------------------------------------------------


def sm2_schedule(
    *,
    interval_days: int,
    ease: float,
    repetitions: int,
    quality: int,
    now: str | datetime | None = None,
) -> dict:
    """Pure SM-2-lite update: returns new interval/ease/repetitions/due_at/last_reviewed_at."""
    if isinstance(quality, bool) or not isinstance(quality, int) or not (0 <= quality <= 5):
        raise ValueError("quality must be an integer between 0 and 5")
    now_dt = parse_dt(now) or datetime.now(UTC)
    if quality < 3:
        new_repetitions = 0
        new_interval = 1
    else:
        new_repetitions = int(repetitions) + 1
        if new_repetitions == 1:
            new_interval = 1
        elif new_repetitions == 2:
            new_interval = 6
        else:
            new_interval = max(1, int(round(float(interval_days) * float(ease))))
    ease_delta = 0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02)
    new_ease = round(max(1.3, float(ease) + ease_delta), 4)
    due_at = to_iso(now_dt + timedelta(days=new_interval))
    return {
        "interval_days": new_interval,
        "ease": new_ease,
        "repetitions": new_repetitions,
        "due_at": due_at,
        "last_reviewed_at": to_iso(now_dt),
    }


def _get_or_default_review(conn: sqlite3.Connection, lesson_id: int) -> dict:
    row = conn.execute("SELECT * FROM reviews WHERE lesson_id = ?", (lesson_id,)).fetchone()
    if row is not None:
        return dict(row)
    lesson = conn.execute("SELECT id, path_id FROM lessons WHERE id = ?", (lesson_id,)).fetchone()
    if lesson is None:
        raise KeyError(f"Lesson {lesson_id} not found")
    return {
        "lesson_id": lesson_id,
        "path_id": lesson["path_id"],
        "due_at": None,
        "interval_days": 1,
        "ease": 2.5,
        "repetitions": 0,
        "last_reviewed_at": None,
    }


def _apply_review(
    conn: sqlite3.Connection, lesson_id: int, quality: int, *, now: str | None = None
) -> dict:
    review = _get_or_default_review(conn, lesson_id)
    result = sm2_schedule(
        interval_days=int(review["interval_days"]),
        ease=float(review["ease"]),
        repetitions=int(review["repetitions"]),
        quality=quality,
        now=now,
    )
    conn.execute(
        "INSERT INTO reviews (lesson_id, path_id, due_at, interval_days, ease, repetitions, "
        "last_reviewed_at) VALUES (?, ?, ?, ?, ?, ?, ?) "
        "ON CONFLICT(lesson_id) DO UPDATE SET path_id = excluded.path_id, "
        "due_at = excluded.due_at, interval_days = excluded.interval_days, "
        "ease = excluded.ease, repetitions = excluded.repetitions, "
        "last_reviewed_at = excluded.last_reviewed_at",
        (
            lesson_id,
            int(review["path_id"]),
            result["due_at"],
            result["interval_days"],
            result["ease"],
            result["repetitions"],
            result["last_reviewed_at"],
        ),
    )
    add_event(
        conn,
        "review_completed",
        path_id=int(review["path_id"]),
        lesson_id=lesson_id,
        created_at=result["last_reviewed_at"],
    )
    conn.commit()
    return {
        "lesson_id": lesson_id,
        "due_at": result["due_at"],
        "interval_days": result["interval_days"],
        "ease": result["ease"],
        "repetitions": result["repetitions"],
    }


def complete_review(
    conn: sqlite3.Connection, lesson_id: int, quality: int, *, now: str | None = None
) -> dict:
    """Record a manual review with an explicit quality (0..5)."""
    if isinstance(quality, bool) or not isinstance(quality, int) or not (0 <= quality <= 5):
        raise ValueError("quality must be an integer between 0 and 5")
    _get_or_default_review(conn, lesson_id)
    result = _apply_review(conn, lesson_id, quality, now=now)
    return {
        "lesson_id": result["lesson_id"],
        "due_at": result["due_at"],
        "interval_days": result["interval_days"],
        "ease": result["ease"],
    }


def review_schedule_pass(
    conn: sqlite3.Connection, lesson_id: int, *, now: str | None = None
) -> dict:
    """Schedule after a passed quiz: q=5 on first pass (interval 1), q=4 afterwards."""
    review = _get_or_default_review(conn, lesson_id)
    quality = 5 if int(review["interval_days"]) == 1 else 4
    return _apply_review(conn, lesson_id, quality, now=now)


def review_schedule_fail(
    conn: sqlite3.Connection, lesson_id: int, *, now: str | None = None
) -> dict:
    """Schedule after a failed quiz: reset with q=2."""
    _get_or_default_review(conn, lesson_id)
    return _apply_review(conn, lesson_id, 2, now=now)


def due_reviews(
    conn: sqlite3.Connection, path_id: int, *, now: str | None = None
) -> list[dict]:
    now_dt = parse_dt(now) or datetime.now(UTC)
    rows = _due_review_rows(conn, path_id, now_dt)
    return [
        {
            "lesson_id": row["lesson_id"],
            "title": row["title"],
            "due_at": row["due_at"],
            "interval_days": row["interval_days"],
        }
        for row in rows
    ]


# --- Streak & dashboard ------------------------------------------------------------------


def _event_counts_by_local_date(conn: sqlite3.Connection) -> dict[date, int]:
    rows = conn.execute("SELECT created_at FROM events").fetchall()
    counts: dict[date, int] = {}
    for row in rows:
        dt = parse_dt(row["created_at"])
        if dt is None:
            continue
        local_day = dt.astimezone(ROME).date()
        counts[local_day] = counts.get(local_day, 0) + 1
    return counts


def compute_streak(conn: sqlite3.Connection, *, today: date | datetime | str | None = None) -> dict:
    """Current/best streak from distinct local (Europe/Rome) event dates."""
    today_date = _coerce_today(today)
    counts = _event_counts_by_local_date(conn)
    active_dates = set(counts.keys())
    today_active = today_date in active_dates
    if today_active:
        cursor = today_date
    elif (today_date - timedelta(days=1)) in active_dates:
        cursor = today_date - timedelta(days=1)
    else:
        cursor = None
    current = 0
    if cursor is not None:
        while cursor in active_dates:
            current += 1
            cursor -= timedelta(days=1)
    best = 0
    run = 0
    previous: date | None = None
    for day in sorted(active_dates):
        if previous is not None and day == previous + timedelta(days=1):
            run += 1
        else:
            run = 1
        best = max(best, run)
        previous = day
    return {"current": current, "best": best, "today_active": today_active}


def compute_activity(
    conn: sqlite3.Connection, *, today: date | datetime | str | None = None, days: int = 14
) -> list[dict]:
    today_date = _coerce_today(today)
    counts = _event_counts_by_local_date(conn)
    activity = []
    for offset in range(days - 1, -1, -1):
        day = today_date - timedelta(days=offset)
        activity.append({"date": day.isoformat(), "count": counts.get(day, 0)})
    return activity


_RECENT_LABELS = {
    "lesson_completed": "Completata: {title}",
    "lesson_reopened": "Riaperta: {title}",
    "quiz_attempt": "Quiz: {title}",
    "review_completed": "Ripasso: {title}",
    "chat_message": "Chat: {title}",
}
_RECENT_FALLBACK_LABELS = {
    "lesson_completed": "Lezione completata",
    "lesson_reopened": "Lezione riaperta",
    "quiz_attempt": "Quiz completato",
    "review_completed": "Ripasso completato",
    "chat_message": "Messaggio al tutor",
}


def dashboard(
    conn: sqlite3.Connection,
    path_id: int,
    *,
    today: date | datetime | str | None = None,
    now: str | None = None,
) -> dict:
    """Dashboard metrics for a path (streak/activity are global learner metrics)."""
    _ensure_path(conn, path_id)
    now_dt = parse_dt(now) or datetime.now(UTC)
    progress = path_progress(conn, path_id)
    streak = compute_streak(conn, today=today)
    activity = compute_activity(conn, today=today)
    attempt_rows = conn.execute(
        "SELECT score, total FROM quiz_attempts WHERE path_id = ?", (path_id,)
    ).fetchall()
    if attempt_rows:
        pcts = [
            round(100 * row["score"] / row["total"]) if row["total"] else 0
            for row in attempt_rows
        ]
        avg_pct = round(sum(pcts) / len(pcts))
    else:
        avg_pct = 0
    review_rows = conn.execute(
        "SELECT due_at FROM reviews WHERE path_id = ?", (path_id,)
    ).fetchall()
    due_count = 0
    next_due: str | None = None
    next_due_dt: datetime | None = None
    for row in review_rows:
        due_dt = parse_dt(row["due_at"])
        if due_dt is None:
            continue
        if due_dt <= now_dt:
            due_count += 1
        if next_due_dt is None or due_dt < next_due_dt:
            next_due_dt = due_dt
            next_due = row["due_at"]
    recent_rows = conn.execute(
        "SELECT e.type, e.lesson_id, e.created_at, l.title AS lesson_title "
        "FROM events e LEFT JOIN lessons l ON l.id = e.lesson_id "
        "WHERE e.path_id = ? ORDER BY e.created_at DESC, e.id DESC LIMIT 8",
        (path_id,),
    ).fetchall()
    recent = []
    for row in recent_rows:
        event_type = row["type"]
        title = row["lesson_title"]
        pattern = _RECENT_LABELS.get(event_type)
        if pattern and title:
            label = pattern.format(title=title)
        else:
            label = _RECENT_FALLBACK_LABELS.get(event_type, event_type)
        recent.append(
            {
                "type": event_type,
                "label": label,
                "lesson_id": row["lesson_id"],
                "created_at": row["created_at"],
            }
        )
    return {
        "path_id": path_id,
        "progress": progress,
        "streak": streak,
        "activity": activity,
        "quiz": {"attempts": len(attempt_rows), "avg_pct": avg_pct},
        "reviews": {"due": due_count, "next_due": next_due},
        "recent": recent,
    }
