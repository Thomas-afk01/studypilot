"""Tests for progress, SM-2 reviews, streak and dashboard metrics."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

import pytest

from studypilot import progress

NOW = "2026-12-18T10:00:00+00:00"
NEXT_DAY = "2026-12-19T10:00:00+00:00"


def _add_event(conn, created_at: str, event_type: str = "chat_message") -> None:
    progress.add_event(conn, event_type, created_at=created_at)
    conn.commit()


# --- lesson status -------------------------------------------------------------------


def test_set_lesson_status_flow_creates_review_and_events(conn, sample_path):
    lesson_id = sample_path["lesson_ids"][0]
    path_id = sample_path["path_id"]
    started = progress.set_lesson_status(conn, lesson_id, "in_progress", now="2026-12-18T09:00:00+00:00")
    assert started["status"] == "in_progress"
    assert started["completed_at"] is None
    assert conn.execute("SELECT COUNT(*) FROM events").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM reviews").fetchone()[0] == 0
    done = progress.set_lesson_status(conn, lesson_id, "done", now=NOW)
    assert done["status"] == "done"
    assert done["completed_at"] == NOW
    events = conn.execute("SELECT type, path_id, lesson_id, created_at FROM events").fetchall()
    assert [(e["type"], e["path_id"], e["lesson_id"], e["created_at"]) for e in events] == [
        ("lesson_completed", path_id, lesson_id, NOW)
    ]
    review = conn.execute("SELECT * FROM reviews WHERE lesson_id = ?", (lesson_id,)).fetchone()
    assert review["path_id"] == path_id
    assert review["due_at"] == "2026-12-19T10:00:00+00:00"
    assert review["interval_days"] == 1
    assert review["ease"] == 2.5
    assert review["repetitions"] == 0
    assert review["last_reviewed_at"] is None


def test_set_lesson_status_same_status_is_idempotent(conn, sample_path):
    lesson_id = sample_path["lesson_ids"][0]
    progress.set_lesson_status(conn, lesson_id, "done", now=NOW)
    again = progress.set_lesson_status(conn, lesson_id, "done", now="2026-12-18T12:00:00+00:00")
    assert again["completed_at"] == NOW
    assert conn.execute("SELECT COUNT(*) FROM events WHERE type = 'lesson_completed'").fetchone()[0] == 1


def test_reopening_done_lesson_clears_review_and_logs_event(conn, sample_path):
    lesson_id = sample_path["lesson_ids"][0]
    progress.set_lesson_status(conn, lesson_id, "done", now=NOW)
    reopened = progress.set_lesson_status(conn, lesson_id, "todo", now=NEXT_DAY)
    assert reopened["status"] == "todo"
    assert reopened["completed_at"] is None
    review_count = conn.execute("SELECT COUNT(*) FROM reviews WHERE lesson_id = ?", (lesson_id,)).fetchone()[0]
    assert review_count == 0
    types = [row["type"] for row in conn.execute("SELECT type FROM events ORDER BY id").fetchall()]
    assert types == ["lesson_completed", "lesson_reopened"]
    # Reopening to in_progress also works.
    progress.set_lesson_status(conn, lesson_id, "done", now=NEXT_DAY)
    reopened_again = progress.set_lesson_status(conn, lesson_id, "in_progress", now="2026-12-20T10:00:00+00:00")
    assert reopened_again["status"] == "in_progress"
    assert reopened_again["completed_at"] is None


def test_todo_can_go_directly_to_done(conn, sample_path):
    lesson_id = sample_path["lesson_ids"][0]
    done = progress.set_lesson_status(conn, lesson_id, "done", now=NOW)
    assert done["status"] == "done"
    assert conn.execute("SELECT COUNT(*) FROM reviews WHERE lesson_id = ?", (lesson_id,)).fetchone()[0] == 1


def test_set_lesson_status_validation(conn, sample_path):
    with pytest.raises(ValueError):
        progress.set_lesson_status(conn, sample_path["lesson_ids"][0], "boh")
    with pytest.raises(KeyError):
        progress.set_lesson_status(conn, 999, "done")


# --- next lesson ---------------------------------------------------------------------


def test_next_lesson_reasons_and_priority(conn, sample_path):
    path_id = sample_path["path_id"]
    lesson_ids = sample_path["lesson_ids"]
    info = progress.next_lesson(conn, path_id, now=NOW)
    assert info["reason"] == "next_todo"
    assert info["lesson"]["id"] == lesson_ids[0]
    assert info["review_due_count"] == 0

    progress.set_lesson_status(conn, lesson_ids[1], "in_progress", now=NOW)
    info = progress.next_lesson(conn, path_id, now=NOW)
    assert info["reason"] == "in_progress"
    assert info["lesson"]["id"] == lesson_ids[1]

    progress.set_lesson_status(conn, lesson_ids[1], "done", now=NOW)
    future = "2026-12-19T12:00:00+00:00"
    info = progress.next_lesson(conn, path_id, now=future)
    assert info["reason"] == "review_due"
    assert info["lesson"]["id"] == lesson_ids[1]
    assert info["review_due_count"] == 1

    # in_progress still wins over a due review, but count is reported.
    progress.set_lesson_status(conn, lesson_ids[0], "in_progress", now=NOW)
    info = progress.next_lesson(conn, path_id, now=future)
    assert info["reason"] == "in_progress"
    assert info["lesson"]["id"] == lesson_ids[0]
    assert info["review_due_count"] == 1


def test_next_lesson_all_done_when_no_due_reviews(conn, sample_path):
    path_id = sample_path["path_id"]
    for lesson_id in sample_path["lesson_ids"]:
        progress.set_lesson_status(conn, lesson_id, "done", now=NOW)
    info = progress.next_lesson(conn, path_id, now="2026-12-18T11:00:00+00:00")
    assert info["reason"] == "all_done"
    assert info["lesson"] is None
    assert info["review_due_count"] == 0
    with pytest.raises(KeyError):
        progress.next_lesson(conn, 999)


# --- SM-2 ----------------------------------------------------------------------------


def test_sm2_schedule_first_three_successful_repetitions():
    first = progress.sm2_schedule(interval_days=1, ease=2.5, repetitions=0, quality=5, now=NOW)
    assert first["interval_days"] == 1
    assert first["ease"] == pytest.approx(2.6)
    assert first["repetitions"] == 1
    assert first["due_at"] == "2026-12-19T10:00:00+00:00"
    assert first["last_reviewed_at"] == NOW
    second = progress.sm2_schedule(interval_days=1, ease=2.6, repetitions=1, quality=5, now=NOW)
    assert second["interval_days"] == 6
    assert second["ease"] == pytest.approx(2.7)
    assert second["repetitions"] == 2
    assert second["due_at"] == "2026-12-24T10:00:00+00:00"
    third = progress.sm2_schedule(interval_days=6, ease=2.7, repetitions=2, quality=4, now=NOW)
    assert third["interval_days"] == 16
    assert third["ease"] == pytest.approx(2.7)
    assert third["repetitions"] == 3


def test_sm2_schedule_failure_resets_and_ease_floor():
    failed = progress.sm2_schedule(interval_days=16, ease=2.7, repetitions=4, quality=2, now=NOW)
    assert failed["repetitions"] == 0
    assert failed["interval_days"] == 1
    assert failed["ease"] == pytest.approx(2.38)
    floored = progress.sm2_schedule(interval_days=1, ease=1.4, repetitions=0, quality=0, now=NOW)
    assert floored["ease"] == pytest.approx(1.3)
    three = progress.sm2_schedule(interval_days=1, ease=2.5, repetitions=0, quality=3, now=NOW)
    assert three["ease"] == pytest.approx(2.36)


def test_sm2_schedule_invalid_quality():
    for bad in (-1, 6, True, "5"):
        with pytest.raises(ValueError):
            progress.sm2_schedule(interval_days=1, ease=2.5, repetitions=0, quality=bad, now=NOW)  # type: ignore[arg-type]


def test_complete_review_updates_row_and_response_shape(conn, sample_path):
    lesson_id = sample_path["lesson_ids"][0]
    progress.set_lesson_status(conn, lesson_id, "done", now=NOW)
    result = progress.complete_review(
        conn, lesson_id, 5, now="2026-12-19T10:00:00+00:00"
    )
    assert set(result) == {"lesson_id", "due_at", "interval_days", "ease"}
    assert result["lesson_id"] == lesson_id
    assert result["interval_days"] == 1
    assert result["ease"] == pytest.approx(2.6)
    assert result["due_at"] == "2026-12-20T10:00:00+00:00"
    review = conn.execute("SELECT * FROM reviews WHERE lesson_id = ?", (lesson_id,)).fetchone()
    assert review["repetitions"] == 1
    assert review["last_reviewed_at"] == "2026-12-19T10:00:00+00:00"
    events = conn.execute("SELECT COUNT(*) FROM events WHERE type = 'review_completed'").fetchone()[0]
    assert events == 1


def test_complete_review_creates_row_when_missing_and_validates(conn, sample_path):
    lesson_id = sample_path["lesson_ids"][0]
    result = progress.complete_review(conn, lesson_id, 4, now=NOW)
    assert result["interval_days"] == 1
    assert result["ease"] == pytest.approx(2.5)
    review = conn.execute("SELECT * FROM reviews WHERE lesson_id = ?", (lesson_id,)).fetchone()
    assert review is not None
    with pytest.raises(ValueError):
        progress.complete_review(conn, lesson_id, 7, now=NOW)
    with pytest.raises(KeyError):
        progress.complete_review(conn, 999, 4, now=NOW)


def test_review_schedule_pass_and_fail_helpers(conn, sample_path):
    lesson_id = sample_path["lesson_ids"][0]
    first = progress.review_schedule_pass(conn, lesson_id, now=NOW)
    assert first["interval_days"] == 1
    assert first["ease"] == pytest.approx(2.6)
    assert first["repetitions"] == 1
    second = progress.review_schedule_pass(conn, lesson_id, now=NOW)
    assert second["interval_days"] == 6
    assert second["ease"] == pytest.approx(2.7)
    assert second["repetitions"] == 2
    third = progress.review_schedule_pass(conn, lesson_id, now=NOW)
    assert third["interval_days"] == 16
    assert third["ease"] == pytest.approx(2.7)
    assert third["repetitions"] == 3
    failed = progress.review_schedule_fail(conn, lesson_id, now=NOW)
    assert failed["interval_days"] == 1
    assert failed["repetitions"] == 0
    assert failed["ease"] == pytest.approx(2.38)


# --- streak & activity ---------------------------------------------------------------


def test_streak_today_and_consecutive_days(conn):
    today = date(2026, 12, 18)
    assert progress.compute_streak(conn, today=today) == {
        "current": 0,
        "best": 0,
        "today_active": False,
    }
    _add_event(conn, "2026-12-16T10:00:00+00:00")
    _add_event(conn, "2026-12-17T10:00:00+00:00")
    _add_event(conn, "2026-12-18T10:00:00+00:00")
    assert progress.compute_streak(conn, today=today) == {
        "current": 3,
        "best": 3,
        "today_active": True,
    }


def test_streak_ends_yesterday_without_today_event(conn):
    today = date(2026, 12, 18)
    _add_event(conn, "2026-12-16T10:00:00+00:00")
    _add_event(conn, "2026-12-17T10:00:00+00:00")
    assert progress.compute_streak(conn, today=today) == {
        "current": 2,
        "best": 2,
        "today_active": False,
    }


def test_streak_breaks_on_gap(conn):
    today = date(2026, 12, 18)
    _add_event(conn, "2026-12-15T10:00:00+00:00")
    _add_event(conn, "2026-12-18T10:00:00+00:00")
    streak = progress.compute_streak(conn, today=today)
    assert streak == {"current": 1, "best": 1, "today_active": True}
    streak_gap = progress.compute_streak(conn, today=date(2026, 12, 20))
    assert streak_gap == {"current": 0, "best": 1, "today_active": False}


def test_streak_best_longer_run_in_past(conn):
    today = date(2026, 12, 18)
    for day in range(1, 6):
        _add_event(conn, f"2026-12-{day:02d}T10:00:00+00:00")
    _add_event(conn, "2026-12-18T10:00:00+00:00")
    streak = progress.compute_streak(conn, today=today)
    assert streak == {"current": 1, "best": 5, "today_active": True}


def test_streak_uses_europe_rome_local_dates(conn):
    # 23:30 UTC on Dec 17 is 00:30 on Dec 18 in Rome (UTC+1).
    _add_event(conn, "2026-12-17T23:30:00+00:00")
    streak = progress.compute_streak(conn, today=date(2026, 12, 18))
    assert streak["today_active"] is True
    assert streak["current"] == 1
    # 00:30+01:00 on Dec 18 = 23:30 UTC Dec 17 -> still local Dec 18.
    _add_event(conn, "2026-12-18T00:30:00+01:00")
    streak = progress.compute_streak(conn, today=date(2026, 12, 18))
    assert streak["today_active"] is True
    assert progress.compute_streak(conn, today=date(2026, 12, 17))["today_active"] is False


def test_activity_last_14_days_oldest_to_newest(conn):
    today = date(2026, 12, 18)
    _add_event(conn, "2026-12-04T10:00:00+00:00")  # today - 14 -> excluded
    _add_event(conn, "2026-12-05T10:00:00+00:00")  # today - 13 -> first entry
    _add_event(conn, "2026-12-17T10:00:00+00:00")
    _add_event(conn, "2026-12-17T11:00:00+00:00")
    _add_event(conn, "2026-12-18T10:00:00+00:00")
    activity = progress.compute_activity(conn, today=today)
    assert len(activity) == 14
    assert activity[0] == {"date": "2026-12-05", "count": 1}
    assert activity[-2] == {"date": "2026-12-17", "count": 2}
    assert activity[-1] == {"date": "2026-12-18", "count": 1}
    assert sum(item["count"] for item in activity) == 4
    assert all(set(item) == {"date", "count"} for item in activity)


# --- due reviews & dashboard ---------------------------------------------------------


def test_due_reviews_filters_and_sorts(conn, sample_path):
    lesson_ids = sample_path["lesson_ids"]
    path_id = sample_path["path_id"]
    progress.set_lesson_status(conn, lesson_ids[1], "done", now=NOW)
    progress.set_lesson_status(conn, lesson_ids[0], "done", now="2026-12-18T11:00:00+00:00")
    # Reviews due 2026-12-19T11:00 and 2026-12-19T10:00.
    due_none = progress.due_reviews(conn, path_id, now="2026-12-18T12:00:00+00:00")
    assert due_none == []
    due = progress.due_reviews(conn, path_id, now="2026-12-19T12:00:00+00:00")
    assert [item["lesson_id"] for item in due] == [lesson_ids[1], lesson_ids[0]]
    assert set(due[0]) == {"lesson_id", "title", "due_at", "interval_days"}
    assert due[0]["title"] == "Lezione due"
    assert due[0]["interval_days"] == 1


def test_dashboard_metrics_and_recent_labels(conn, sample_path):
    path_id = sample_path["path_id"]
    lesson_ids = sample_path["lesson_ids"]
    progress.set_lesson_status(conn, lesson_ids[0], "done", now="2026-12-17T10:00:00+00:00")
    progress.set_lesson_status(conn, lesson_ids[1], "done", now="2026-12-18T09:00:00+00:00")
    # Reviews now due: lesson 1 (Dec 18 10:00) and lesson 2 (Dec 19 09:00).
    quiz_id = conn.execute(
        "INSERT INTO quizzes (lesson_id, path_id, questions_json, created_at) "
        "VALUES (?, ?, '[]', ?)",
        (lesson_ids[0], path_id, "2026-12-17T10:00:00+00:00"),
    ).lastrowid
    for score, total, created in ((3, 4, "2026-12-17T11:00:00+00:00"), (4, 4, "2026-12-18T09:30:00+00:00")):
        conn.execute(
            "INSERT INTO quiz_attempts (quiz_id, lesson_id, path_id, answers_json, score, total, "
            "created_at) VALUES (?, ?, ?, '[]', ?, ?, ?)",
            (quiz_id, lesson_ids[0], path_id, score, total, created),
        )
    conn.commit()
    data = progress.dashboard(
        conn,
        path_id,
        today=date(2026, 12, 18),
        now="2026-12-18T12:00:00+00:00",
    )
    assert data["path_id"] == path_id
    assert data["progress"] == {
        "done": 2,
        "total": 4,
        "pct": 50,
        "est_minutes": 80,
        "minutes_done": 40,
    }
    assert data["streak"] == {"current": 2, "best": 2, "today_active": True}
    assert len(data["activity"]) == 14
    assert data["quiz"] == {"attempts": 2, "avg_pct": 88}
    assert data["reviews"] == {"due": 1, "next_due": "2026-12-18T10:00:00+00:00"}
    assert data["recent"][0]["type"] == "lesson_completed"
    assert data["recent"][0]["label"] == "Completata: Lezione due"
    assert data["recent"][0]["lesson_id"] == lesson_ids[1]
    assert set(data["recent"][0]) == {"type", "label", "lesson_id", "created_at"}


def test_dashboard_recent_limits_to_eight_and_labels_events(conn, sample_path):
    path_id = sample_path["path_id"]
    lesson_id = sample_path["lesson_ids"][0]
    progress.add_event(conn, "quiz_attempt", path_id=path_id, lesson_id=lesson_id, created_at="2026-12-01T10:00:00+00:00")
    progress.add_event(conn, "review_completed", path_id=path_id, lesson_id=lesson_id, created_at="2026-12-02T10:00:00+00:00")
    progress.add_event(conn, "lesson_reopened", path_id=path_id, lesson_id=lesson_id, created_at="2026-12-03T10:00:00+00:00")
    progress.add_event(conn, "chat_message", path_id=path_id, lesson_id=lesson_id, created_at="2026-12-04T10:00:00+00:00")
    for day in range(5, 13):
        progress.add_event(conn, "chat_message", path_id=path_id, lesson_id=lesson_id, created_at=f"2026-12-{day:02d}T10:00:00+00:00")
    conn.commit()
    data = progress.dashboard(conn, path_id, today=date(2026, 12, 18), now="2026-12-18T12:00:00+00:00")
    recent = data["recent"]
    assert len(recent) == 8
    assert recent[0]["created_at"] == "2026-12-12T10:00:00+00:00"
    all_events = progress.dashboard(conn, path_id, today=date(2026, 12, 18), now="2026-12-18T12:00:00+00:00")
    assert all_events["quiz"]["attempts"] == 0
    # Check labels from the four typed events on a fresh path with few events.
    labels = {}
    for event_type in ("lesson_completed", "quiz_attempt", "review_completed", "lesson_reopened", "chat_message"):
        conn.execute("DELETE FROM events")
        progress.add_event(conn, event_type, path_id=path_id, lesson_id=lesson_id, created_at="2026-12-18T10:00:00+00:00")
        conn.commit()
        labels[event_type] = progress.dashboard(conn, path_id, now="2026-12-18T12:00:00+00:00")["recent"][0]["label"]
    assert labels == {
        "lesson_completed": "Completata: Lezione uno",
        "quiz_attempt": "Quiz: Lezione uno",
        "review_completed": "Ripasso: Lezione uno",
        "lesson_reopened": "Riaperta: Lezione uno",
        "chat_message": "Chat: Lezione uno",
    }


def test_dashboard_empty_path(conn, sample_path):
    data = progress.dashboard(
        conn, sample_path["path_id"], today=date(2026, 12, 18), now="2026-12-18T12:00:00+00:00"
    )
    assert data["progress"]["done"] == 0
    assert data["quiz"] == {"attempts": 0, "avg_pct": 0}
    assert data["reviews"] == {"due": 0, "next_due": None}
    assert data["recent"] == []
    with pytest.raises(KeyError):
        progress.dashboard(conn, 999)


def test_parse_dt_helpers():
    assert progress.parse_dt("2026-12-18T10:00:00+00:00") == datetime(
        2026, 12, 18, 10, 0, tzinfo=UTC
    )
    assert progress.parse_dt("2026-12-18T11:00:00+01:00") == datetime(
        2026, 12, 18, 10, 0, tzinfo=UTC
    )
    assert progress.parse_dt("bad") is None
    assert progress.to_iso(datetime(2026, 12, 18, 10, 0, tzinfo=UTC)) == NOW
    assert progress._coerce_today(today="2026-12-18") == date(2026, 12, 18)
    assert progress._coerce_today(today=date(2026, 12, 18) - timedelta(days=1)) == date(2026, 12, 17)
