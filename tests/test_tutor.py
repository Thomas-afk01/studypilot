"""Tests for lesson content, grounded tutor chat and quiz generation/grading."""

from __future__ import annotations

import json

import pytest
from conftest import FakeLLM

from studypilot import llm, progress, tutor

SECTION_TITLES = [
    "## Obiettivo",
    "## In breve",
    "## Concetti chiave",
    "## Esempio pratico",
    "## Esercizio",
    "## Autoverifica",
]


def _valid_quiz(num: int = 4) -> dict:
    return {
        "questions": [
            {
                "question": f"Domanda {index}?",
                "options": ["A", "B", "C", "D"],
                "answer_index": index % 4,
                "explanation": f"Spiegazione {index}",
            }
            for index in range(num)
        ]
    }


def _offline_client() -> llm.LLMClient:
    return llm.LLMClient(base_url="", api_key=None, model="")


# --- lesson content ------------------------------------------------------------------


def test_template_lesson_content_has_six_sections_and_is_deterministic():
    lesson = {
        "title": "Lezione uno",
        "objective": "Imparare il concetto base.",
        "notes_md": "Testo introduttivo della lezione. Seconda frase utile.\n- Punto uno\n- Punto due\n- Punto tre",
    }
    first = tutor.template_lesson_content(lesson)
    second = tutor.template_lesson_content(lesson)
    assert first == second
    for section in SECTION_TITLES:
        assert section in first
    assert "Imparare il concetto base." in first
    assert "- Punto uno" in first
    assert "<details>" in first
    assert "<summary>Risposte</summary>" in first
    assert "Testo introduttivo della lezione." in first


def test_template_lesson_content_generic_fallback_without_notes():
    content = tutor.template_lesson_content({"title": "Lezione vuota", "objective": "", "notes_md": ""})
    for section in SECTION_TITLES:
        assert section in content
    assert "Lezione vuota" in content
    assert "Concetti chiave" in content
    # Three key points minimum even with no notes.
    key_section = content.split("## Concetti chiave")[1].split("## Esempio pratico")[0]
    assert key_section.count("- ") >= 3


def test_generate_lesson_content_offline_template_and_cache(conn, sample_source):
    lesson_id = sample_source["lesson_ids"][0]
    first = tutor.generate_lesson_content(
        conn, lesson_id, client=_offline_client(), now="2026-12-18T10:00:00+00:00"
    )
    assert first["cached"] is False
    assert first["engine"] == "template"
    for section in SECTION_TITLES:
        assert section in first["content_md"]
    row = conn.execute("SELECT * FROM lessons WHERE id = ?", (lesson_id,)).fetchone()
    assert row["content_engine"] == "template"
    assert row["content_md"] == first["content_md"]
    cached = tutor.generate_lesson_content(conn, lesson_id, client=_offline_client())
    assert cached["cached"] is True
    assert cached["engine"] == "template"
    assert cached["content_md"] == first["content_md"]
    forced = tutor.generate_lesson_content(
        conn, lesson_id, force=True, client=_offline_client(), now="2026-12-19T10:00:00+00:00"
    )
    assert forced["cached"] is False


def test_generate_lesson_content_ai_success(conn, sample_source):
    lesson_id = sample_source["lesson_ids"][0]
    ai_markdown = "## Obiettivo\nObiettivo AI\n## In breve\nRiassunto AI\n"
    fake = FakeLLM(responses=[ai_markdown])
    result = tutor.generate_lesson_content(conn, lesson_id, client=fake)
    assert result["engine"] == "ai"
    assert result["cached"] is False
    assert result["content_md"] == ai_markdown.strip()
    assert fake.calls[0][0] == "complete"
    system_prompt = fake.calls[0][1][0]["content"]
    assert "Lezione uno" in system_prompt
    assert "[1] fonte: SQL per il team ops" in system_prompt
    assert fake.calls[0][2]["json_mode"] is False


def test_generate_lesson_content_falls_back_on_bad_ai_output(conn, sample_source):
    lesson_id = sample_source["lesson_ids"][0]
    fake = FakeLLM(responses=["solo testo senza sezioni"])
    result = tutor.generate_lesson_content(conn, lesson_id, client=fake)
    assert result["engine"] == "template"
    for section in SECTION_TITLES:
        assert section in result["content_md"]
    fake_error = FakeLLM(error=llm.LLMError("down"))
    forced = tutor.generate_lesson_content(conn, lesson_id, force=True, client=fake_error)
    assert forced["engine"] == "template"


def test_generate_lesson_content_unknown_lesson(conn):
    with pytest.raises(KeyError):
        tutor.generate_lesson_content(conn, 999, client=_offline_client())


# --- chat ----------------------------------------------------------------------------


def test_chat_offline_uses_sources_and_persists_messages(conn, sample_source):
    lesson_id = sample_source["lesson_ids"][0]
    result = tutor.chat(
        conn,
        lesson_id,
        "Come faccio una query sui ticket aperti?",
        client=_offline_client(),
        now="2026-12-18T10:00:00+00:00",
    )
    assert result["engine"] == "offline"
    reply = result["reply"]
    assert reply["role"] == "assistant"
    assert reply["engine"] == "offline"
    assert tutor.OFFLINE_HEADER in reply["content"]
    assert "[fonte:" in reply["content"]
    assert 1 <= len(reply["citations"]) <= 2
    citation = reply["citations"][0]
    assert set(citation) == {"source_id", "title", "heading", "snippet"}
    assert citation["source_id"] == sample_source["source_id"]
    assert citation["title"] == "SQL per il team ops"
    messages = tutor.list_messages(conn, lesson_id)
    assert len(messages) == 2
    assert messages[0]["role"] == "user"
    assert messages[0]["content"] == "Come faccio una query sui ticket aperti?"
    assert messages[0]["citations"] == []
    assert messages[1]["id"] == reply["id"]
    assert messages[1]["citations"] == reply["citations"]
    events = conn.execute(
        "SELECT type, lesson_id FROM events WHERE type = 'chat_message'"
    ).fetchall()
    assert len(events) == 1
    assert events[0]["lesson_id"] == lesson_id


def test_chat_offline_without_sources_explains_configuration(conn, sample_path):
    lesson_id = sample_path["lesson_ids"][0]
    result = tutor.chat(conn, lesson_id, "Cosa devo studiare?", client=_offline_client())
    reply = result["reply"]
    assert result["engine"] == "offline"
    assert reply["citations"] == []
    assert tutor.OFFLINE_HEADER in reply["content"]
    assert "STUDY_PILOT_BASE_URL" in reply["content"]
    assert "Impostazioni" in reply["content"]


def test_chat_rejects_empty_message_and_unknown_lesson(conn, sample_path):
    with pytest.raises(ValueError):
        tutor.chat(conn, sample_path["lesson_ids"][0], "   ", client=_offline_client())
    with pytest.raises(KeyError):
        tutor.chat(conn, 999, "ciao", client=_offline_client())


def test_chat_ai_uses_prompt_history_and_returns_citations(conn, sample_source):
    lesson_id = sample_source["lesson_ids"][0]
    now = "2026-12-18T10:00:00+00:00"
    for index in range(8):
        role = "user" if index % 2 == 0 else "assistant"
        conn.execute(
            "INSERT INTO messages (path_id, lesson_id, role, content, citations_json, engine, "
            "created_at) VALUES (?, ?, ?, ?, '[]', NULL, ?)",
            (sample_source["path_id"], lesson_id, role, f"msg {index + 1}", now),
        )
    conn.commit()
    fake = FakeLLM(responses=["Risposta AI con [fonte: SQL per il team ops § Query di base]"])
    result = tutor.chat(
        conn,
        lesson_id,
        "Come faccio una query sui ticket?",
        client=fake,
        now="2026-12-18T11:00:00+00:00",
    )
    assert result["engine"] == "ai"
    assert result["reply"]["content"].startswith("Risposta AI")
    assert result["reply"]["engine"] == "ai"
    assert result["reply"]["citations"]
    assert result["reply"]["citations"][0]["title"] == "SQL per il team ops"
    assert fake.calls[0][0] == "complete"
    sent_messages = fake.calls[0][1]
    assert sent_messages[0]["role"] == "system"
    assert "Lezione uno" in sent_messages[0]["content"]
    assert "non inventare" in sent_messages[0]["content"].lower()
    assert "[1] fonte: SQL per il team ops" in sent_messages[0]["content"]
    # last 6 history messages + system + current user message
    assert len(sent_messages) == 8
    assert sent_messages[1]["content"] == "msg 3"
    assert sent_messages[-1] == {"role": "user", "content": "Come faccio una query sui ticket?"}


def test_chat_ai_failure_falls_back_to_offline(conn, sample_source):
    lesson_id = sample_source["lesson_ids"][0]
    fake = FakeLLM(error=llm.LLMError("provider down"))
    result = tutor.chat(
        conn, lesson_id, "Query sui ticket", client=fake, now="2026-12-18T10:00:00+00:00"
    )
    assert result["engine"] == "offline"
    assert tutor.OFFLINE_HEADER in result["reply"]["content"]
    assert 1 <= len(result["reply"]["citations"]) <= 2
    assert fake.calls


def test_list_messages_handles_bad_citations_json(conn, sample_path):
    lesson_id = sample_path["lesson_ids"][0]
    conn.execute(
        "INSERT INTO messages (path_id, lesson_id, role, content, citations_json, engine, "
        "created_at) VALUES (?, ?, 'assistant', 'x', 'not-json', 'ai', '2026-01-01T00:00:00+00:00')",
        (sample_path["path_id"], lesson_id),
    )
    conn.commit()
    messages = tutor.list_messages(conn, lesson_id)
    assert messages[0]["citations"] == []


# --- quiz ----------------------------------------------------------------------------


def test_generate_quiz_requires_ai(conn, sample_path):
    with pytest.raises(tutor.AIUnavailable):
        tutor.generate_quiz(conn, sample_path["lesson_ids"][0], client=_offline_client())
    rows = conn.execute("SELECT COUNT(*) FROM quizzes").fetchone()[0]
    assert rows == 0


def test_generate_quiz_success_cache_and_force(conn, sample_source):
    lesson_id = sample_source["lesson_ids"][0]
    fake = FakeLLM(json_responses=[_valid_quiz(4)])
    result = tutor.generate_quiz(conn, lesson_id, client=fake, now="2026-12-18T10:00:00+00:00")
    assert result["cached"] is False
    assert result["lesson_id"] == lesson_id
    assert len(result["questions"]) == 4
    assert result["questions"][0] == {
        "question": "Domanda 0?",
        "options": ["A", "B", "C", "D"],
        "answer_index": 0,
        "explanation": "Spiegazione 0",
    }
    assert fake.calls[0][0] == "complete_json"
    prompt = fake.calls[0][1][0]["content"]
    assert "esattamente 4 domande" in prompt
    assert "Lezione uno" in prompt
    row = conn.execute("SELECT * FROM quizzes WHERE id = ?", (result["quiz_id"],)).fetchone()
    assert json.loads(row["questions_json"]) == result["questions"]

    fake_cached = FakeLLM()
    cached = tutor.generate_quiz(conn, lesson_id, client=fake_cached)
    assert cached["cached"] is True
    assert cached["quiz_id"] == result["quiz_id"]
    assert cached["questions"] == result["questions"]
    assert fake_cached.calls == []

    fake_force = FakeLLM(json_responses=[_valid_quiz(4)])
    forced = tutor.generate_quiz(conn, lesson_id, force=True, client=fake_force)
    assert forced["cached"] is False
    assert forced["quiz_id"] != result["quiz_id"]


def test_generate_quiz_retries_once_on_invalid_payload(conn, sample_path):
    lesson_id = sample_path["lesson_ids"][0]
    bad = _valid_quiz(3)
    fake = FakeLLM(json_responses=[bad, _valid_quiz(4)])
    result = tutor.generate_quiz(conn, lesson_id, num_questions=4, client=fake)
    assert len(result["questions"]) == 4
    assert len(fake.calls) == 2
    retry_messages = fake.calls[1][1]
    assert retry_messages[-1]["role"] == "user"
    assert "non rispettava lo schema richiesto" in retry_messages[-1]["content"]
    assert "esattamente 4 domande" in retry_messages[-1]["content"]


def test_generate_quiz_invalid_twice_raises_llm_error(conn, sample_path):
    lesson_id = sample_path["lesson_ids"][0]
    fake = FakeLLM(json_responses=[_valid_quiz(2), _valid_quiz(2)])
    with pytest.raises(llm.LLMError):
        tutor.generate_quiz(conn, lesson_id, num_questions=4, client=fake)
    assert conn.execute("SELECT COUNT(*) FROM quizzes").fetchone()[0] == 0


def test_generate_quiz_clamps_num_questions_and_unknown_lesson(conn, sample_path):
    lesson_id = sample_path["lesson_ids"][0]
    fake = FakeLLM(json_responses=[_valid_quiz(10)])
    result = tutor.generate_quiz(conn, lesson_id, num_questions=50, client=fake)
    assert len(result["questions"]) == 10
    assert "esattamente 10 domande" in fake.calls[0][1][0]["content"]
    fake_low = FakeLLM(json_responses=[_valid_quiz(2)])
    result_low = tutor.generate_quiz(
        conn, lesson_id, num_questions=1, force=True, client=fake_low
    )
    assert len(result_low["questions"]) == 2
    with pytest.raises(KeyError):
        tutor.generate_quiz(conn, 999, client=fake)


def test_generate_quiz_propagates_llm_error(conn, sample_path):
    fake = FakeLLM(error=llm.LLMError("boom"))
    with pytest.raises(llm.LLMError):
        tutor.generate_quiz(conn, sample_path["lesson_ids"][0], client=fake)


def test_validate_quiz_payload_rejects_bad_shapes():
    assert tutor.validate_quiz_payload("x", 1) is None
    assert tutor.validate_quiz_payload({"questions": []}, 1) is None
    base = _valid_quiz(1)
    bad_option = json.loads(json.dumps(base))
    bad_option["questions"][0]["options"] = ["A", "B", "C"]
    assert tutor.validate_quiz_payload(bad_option, 1) is None
    empty_option = json.loads(json.dumps(base))
    empty_option["questions"][0]["options"][1] = "  "
    assert tutor.validate_quiz_payload(empty_option, 1) is None
    bad_index = json.loads(json.dumps(base))
    bad_index["questions"][0]["answer_index"] = 4
    assert tutor.validate_quiz_payload(bad_index, 1) is None
    bool_index = json.loads(json.dumps(base))
    bool_index["questions"][0]["answer_index"] = True
    assert tutor.validate_quiz_payload(bool_index, 1) is None
    empty_question = json.loads(json.dumps(base))
    empty_question["questions"][0]["question"] = " "
    assert tutor.validate_quiz_payload(empty_question, 1) is None
    missing_explanation = json.loads(json.dumps(base))
    missing_explanation["questions"][0].pop("explanation")
    assert tutor.validate_quiz_payload(missing_explanation, 1) is None


def _create_quiz(conn, lesson_id, fake_payload=None):
    fake = FakeLLM(json_responses=[fake_payload or _valid_quiz(4)])
    return tutor.generate_quiz(
        conn, lesson_id, client=fake, now="2026-12-18T10:00:00+00:00"
    )


def test_grade_attempt_passed_schedules_review(conn, sample_path):
    lesson_id = sample_path["lesson_ids"][0]
    progress.set_lesson_status(conn, lesson_id, "done", now="2026-12-18T09:00:00+00:00")
    quiz = _create_quiz(conn, lesson_id)
    result = tutor.grade_attempt(
        conn,
        quiz["quiz_id"],
        [0, 1, 2, 0],
        now="2026-12-18T11:00:00+00:00",
    )
    assert result["score"] == 3
    assert result["total"] == 4
    assert result["pct"] == 75
    assert result["passed"] is True
    assert len(result["feedback"]) == 4
    assert result["feedback"][0]["correct"] is True
    assert result["feedback"][3]["correct"] is False
    assert result["feedback"][3]["correct_index"] == 3
    assert result["feedback"][3]["explanation"] == "Spiegazione 3"
    assert result["review_due_at"] == "2026-12-19T11:00:00+00:00"
    attempt = conn.execute("SELECT * FROM quiz_attempts WHERE quiz_id = ?", (quiz["quiz_id"],)).fetchone()
    assert attempt["score"] == 3
    assert attempt["total"] == 4
    assert json.loads(attempt["answers_json"]) == [0, 1, 2, 0]
    review = conn.execute("SELECT * FROM reviews WHERE lesson_id = ?", (lesson_id,)).fetchone()
    assert review["interval_days"] == 1
    assert review["repetitions"] == 1
    assert review["ease"] == pytest.approx(2.6)
    event_types = {
        row["type"]
        for row in conn.execute("SELECT type FROM events WHERE lesson_id = ?", (lesson_id,)).fetchall()
    }
    assert {"quiz_attempt", "review_completed"} <= event_types


def test_grade_attempt_failed_resets_review(conn, sample_path):
    lesson_id = sample_path["lesson_ids"][0]
    progress.set_lesson_status(conn, lesson_id, "done", now="2026-12-18T09:00:00+00:00")
    quiz = _create_quiz(conn, lesson_id)
    result = tutor.grade_attempt(
        conn, quiz["quiz_id"], [0, 0, 0, 0], now="2026-12-18T11:00:00+00:00"
    )
    assert result["score"] == 1
    assert result["pct"] == 25
    assert result["passed"] is False
    assert result["review_due_at"] == "2026-12-19T11:00:00+00:00"
    review = conn.execute("SELECT * FROM reviews WHERE lesson_id = ?", (lesson_id,)).fetchone()
    assert review["interval_days"] == 1
    assert review["repetitions"] == 0
    assert review["ease"] == pytest.approx(2.18)


def test_grade_attempt_on_incomplete_lesson_does_not_schedule_review(conn, sample_path):
    lesson_id = sample_path["lesson_ids"][0]
    quiz = _create_quiz(conn, lesson_id)
    for answers in ([0, 1, 2, 0], [0, 0, 0, 0]):
        result = tutor.grade_attempt(
            conn, quiz["quiz_id"], answers, now="2026-12-18T11:00:00+00:00"
        )
        assert result["review_due_at"] is None
    reviews = conn.execute(
        "SELECT COUNT(*) FROM reviews WHERE lesson_id = ?", (lesson_id,)
    ).fetchone()[0]
    assert reviews == 0
    event_types = {
        row["type"]
        for row in conn.execute("SELECT type FROM events WHERE lesson_id = ?", (lesson_id,)).fetchall()
    }
    assert "quiz_attempt" in event_types
    assert "review_completed" not in event_types


def test_grade_attempt_validation_errors(conn, sample_path):
    lesson_id = sample_path["lesson_ids"][0]
    quiz = _create_quiz(conn, lesson_id)
    with pytest.raises(ValueError):
        tutor.grade_attempt(conn, quiz["quiz_id"], [0, 1, 2])
    with pytest.raises(ValueError):
        tutor.grade_attempt(conn, quiz["quiz_id"], [0, 1, 2, True])
    with pytest.raises(KeyError):
        tutor.grade_attempt(conn, 999, [0, 1, 2, 3])
