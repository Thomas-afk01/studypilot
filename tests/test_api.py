"""API tests via fastapi.testclient.TestClient with tmp SQLite (no network)."""

from __future__ import annotations

from conftest import SAMPLE_SOURCE, FakeLLM
from fastapi.testclient import TestClient

from studypilot import db
from studypilot.api import create_app
from studypilot.llm import LLMError

PLAN_MD = """# Piano API

Descrizione del piano API.

## Modulo uno

### Lezione uno
Obiettivo uno della lezione. (15 min)

### Lezione due
Obiettivo due della lezione. (25 min)
"""

AI_PLAN = {
    "title": "Piano AI",
    "description": "Descrizione AI",
    "modules": [
        {
            "title": "Modulo AI 1",
            "description": "Primo",
            "est_minutes": 40,
            "lessons": [{"title": "Lezione AI 1", "objective": "Obiettivo AI 1.", "est_minutes": 40}],
        },
        {
            "title": "Modulo AI 2",
            "description": "Secondo",
            "est_minutes": 30,
            "lessons": [{"title": "Lezione AI 2", "objective": "Obiettivo AI 2.", "est_minutes": 30}],
        },
    ],
}

VALID_QUIZ = {
    "questions": [
        {
            "question": f"Domanda {index}?",
            "options": ["A", "B", "C", "D"],
            "answer_index": index % 4,
            "explanation": f"Spiegazione {index}",
        }
        for index in range(4)
    ]
}


def _create_path(client: TestClient, **overrides) -> dict:
    payload = {"plan_markdown": PLAN_MD}
    payload.update(overrides)
    response = client.post("/api/paths", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def _db_conn(client: TestClient):
    return db.connect(client.app.state.db_path)


def test_index_page_and_static_assets(client):
    page = client.get("/")
    assert page.status_code == 200
    assert "text/html" in page.headers["content-type"]
    assert "/static/app.js" in page.text
    assert "/static/style.css" in page.text
    assert "StudyPilot" in page.text
    assert client.get("/static/app.js").status_code == 200
    assert client.get("/static/style.css").status_code == 200


def test_health_default(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "version": "0.1.0",
        "name": "studypilot",
        "ai": {
            "configured": False,
            "provider": "openai_compatible",
            "model": "gpt-4o-mini",
        },
    }


def test_settings_get_and_put_semantics(client):
    initial = client.get("/api/settings").json()
    assert initial == {
        "base_url": "https://api.openai.com/v1",
        "model": "gpt-4o-mini",
        "api_key_set": False,
        "provider": "openai_compatible",
        "configured": False,
        "env_override": {"base_url": False, "model": False, "api_key": False},
        "source": "default",
    }
    assert "api_key" not in initial
    updated = client.put(
        "/api/settings",
        json={"base_url": "http://localhost:11434/v1", "model": "llama3.1", "provider": "ignored"},
    ).json()
    assert updated["base_url"] == "http://localhost:11434/v1"
    assert updated["model"] == "llama3.1"
    assert updated["provider"] == "ollama"
    assert updated["configured"] is True
    assert updated["api_key_set"] is False
    assert updated["source"] == "db"
    # Set then keep api_key with empty string.
    with_key = client.put("/api/settings", json={"api_key": "sk-test"}).json()
    assert with_key["api_key_set"] is True
    assert "sk-test" not in str(with_key)
    kept = client.put("/api/settings", json={"api_key": ""}).json()
    assert kept["api_key_set"] is True
    # Null clears it.
    cleared = client.put("/api/settings", json={"api_key": None}).json()
    assert cleared["api_key_set"] is False
    # Health reflects configured=true for ollama without key.
    health = client.get("/api/health").json()
    assert health["ai"] == {"configured": True, "provider": "ollama", "model": "llama3.1"}
    # Clear base_url/model -> fall back to defaults.
    back = client.put("/api/settings", json={"base_url": None, "model": ""}).json()
    assert back["base_url"] == "https://api.openai.com/v1"
    assert back["model"] == "gpt-4o-mini"
    assert back["source"] == "default"


def test_settings_env_resolution_and_configured(client, monkeypatch):
    monkeypatch.setenv("STUDY_PILOT_BASE_URL", "https://api.openrouter.ai/v1")
    monkeypatch.setenv("STUDY_PILOT_API_KEY", "sk-env")
    payload = client.get("/api/settings").json()
    assert payload["source"] == "env"
    assert payload["configured"] is True
    assert payload["api_key_set"] is True
    assert payload["env_override"] == {"base_url": True, "model": False, "api_key": True}
    assert "sk-env" not in str(payload)
    health = client.get("/api/health").json()
    assert health["ai"]["configured"] is True
    assert health["ai"]["provider"] == "openai_compatible"


def test_create_path_from_markdown_and_list(client):
    path = _create_path(client, goal="Il mio obiettivo")
    assert path["title"] == "Piano API"
    assert path["goal"] == "Il mio obiettivo"
    assert path["description"] == "Descrizione del piano API."
    assert path["source_type"] == "plan_md"
    assert len(path["modules"]) == 1
    module = path["modules"][0]
    assert module["title"] == "Modulo uno"
    assert module["est_minutes"] == 40
    lessons = module["lessons"]
    assert [lesson["title"] for lesson in lessons] == ["Lezione uno", "Lezione due"]
    assert lessons[0]["status"] == "todo"
    assert lessons[0]["est_minutes"] == 15
    assert lessons[0]["completed_at"] is None
    assert set(lessons[0]) == {
        "id",
        "position",
        "title",
        "objective",
        "status",
        "est_minutes",
        "completed_at",
    }
    assert path["progress"] == {"done": 0, "total": 2, "pct": 0, "est_minutes": 40}
    assert path["next_lesson_id"] == lessons[0]["id"]
    listing = client.get("/api/paths").json()
    assert len(listing["paths"]) == 1
    assert listing["paths"][0] == {
        "id": path["id"],
        "title": "Piano API",
        "goal": "Il mio obiettivo",
        "source_type": "plan_md",
        "created_at": path["created_at"],
        "lesson_count": 2,
        "done_count": 0,
        "pct": 0,
    }


def test_create_path_from_goal_offline_template_and_title_override(client):
    response = client.post(
        "/api/paths",
        json={"goal": "voglio imparare SQL", "title": "Titolo custom"},
    )
    assert response.status_code == 201
    path = response.json()
    assert path["source_type"] == "goal_template"
    assert path["title"] == "Titolo custom"
    assert path["goal"] == "voglio imparare SQL"
    total = sum(len(module["lessons"]) for module in path["modules"])
    assert len(path["modules"]) == 5
    assert 12 <= total <= 14
    assert path["progress"]["total"] == total
    # use_ai=false also uses the template without any provider.
    response = client.post(
        "/api/paths",
        json={"goal": "imparare Python", "use_ai": False, "title": None},
    )
    assert response.status_code == 201
    assert response.json()["source_type"] == "goal_template"


def test_create_path_from_goal_with_fake_ai(tmp_path):
    fake = FakeLLM(json_responses=[AI_PLAN])
    app = create_app(str(tmp_path / "ai.db"), llm_client=fake)
    with TestClient(app) as client:
        response = client.post("/api/paths", json={"goal": "imparare SQL"})
        assert response.status_code == 201
        path = response.json()
        assert path["source_type"] == "goal_ai"
        assert path["title"] == "Piano AI"
        assert path["modules"][0]["lessons"][0]["title"] == "Lezione AI 1"
        assert fake.calls[0][0] == "complete_json"
        # Invalid AI payload falls back to the template.
        fake_invalid = FakeLLM(json_responses=[{"title": "Bad", "modules": []}])
        app2 = create_app(str(tmp_path / "ai2.db"), llm_client=fake_invalid)
    with TestClient(app2) as client2:
        fallback = client2.post("/api/paths", json={"goal": "imparare SQL"}).json()
        assert fallback["source_type"] == "goal_template"


def test_create_path_validation_errors(client):
    assert client.post("/api/paths", json={}).status_code == 422
    response = client.post("/api/paths", json={"plan_markdown": "nessun modulo qui"})
    assert response.status_code == 422
    assert "detail" in response.json()
    assert client.get("/api/paths/999").status_code == 404


def test_get_path_detail_and_delete(client):
    path = _create_path(client)
    detail = client.get(f"/api/paths/{path['id']}").json()
    assert detail["id"] == path["id"]
    assert detail["modules"][0]["lessons"][0]["id"] == path["next_lesson_id"]
    first_lesson = detail["modules"][0]["lessons"][0]["id"]
    client.patch(f"/api/lessons/{first_lesson}", json={"status": "done"})
    deleted = client.delete(f"/api/paths/{path['id']}")
    assert deleted.status_code == 200
    assert deleted.json() == {"deleted": True}
    assert client.get(f"/api/paths/{path['id']}").status_code == 404
    assert client.delete(f"/api/paths/{path['id']}").status_code == 404
    assert client.get(f"/api/paths/{path['id']}/dashboard").status_code == 404
    assert client.get(f"/api/paths/{path['id']}/next").status_code == 404
    lesson_id = path["modules"][0]["lessons"][0]["id"]
    assert client.get(f"/api/lessons/{lesson_id}").status_code == 404
    # Deleting a path also clears its activity events (no orphan contributions to the streak).
    other = _create_path(client, title="Secondo piano")
    other_lesson = other["modules"][0]["lessons"][0]["id"]
    client.patch(f"/api/lessons/{other_lesson}", json={"status": "done"})
    dash_before = client.get(f"/api/paths/{other['id']}/dashboard").json()
    assert dash_before["streak"]["today_active"] is True
    assert client.delete(f"/api/paths/{other['id']}").status_code == 200
    third = _create_path(client, title="Terzo piano")
    dash_after = client.get(f"/api/paths/{third['id']}/dashboard").json()
    assert dash_after["streak"] == {"current": 0, "best": 0, "today_active": False}
    assert sum(day["count"] for day in dash_after["activity"]) == 0


def test_next_endpoint_transitions_and_review_due(client):
    path = _create_path(client)
    path_id = path["id"]
    first_id = path["modules"][0]["lessons"][0]["id"]
    second_id = path["modules"][0]["lessons"][1]["id"]
    info = client.get(f"/api/paths/{path_id}/next").json()
    assert info["reason"] == "next_todo"
    assert info["lesson"]["id"] == first_id
    assert info["review_due_count"] == 0
    # Start second lesson -> in_progress priority.
    assert client.patch(f"/api/lessons/{second_id}", json={"status": "in_progress"}).status_code == 200
    info = client.get(f"/api/paths/{path_id}/next").json()
    assert info["reason"] == "in_progress"
    assert info["lesson"]["id"] == second_id
    # Complete both lessons; reviews are due tomorrow -> all_done now.
    client.patch(f"/api/lessons/{first_id}", json={"status": "done"})
    client.patch(f"/api/lessons/{second_id}", json={"status": "done"})
    info = client.get(f"/api/paths/{path_id}/next").json()
    assert info["reason"] == "all_done"
    assert info["lesson"] is None
    assert info["review_due_count"] == 0
    # Force a review due in the past -> review_due.
    conn = _db_conn(client)
    try:
        conn.execute("UPDATE reviews SET due_at = '2020-01-01T00:00:00+00:00' WHERE path_id = ?", (path_id,))
        conn.commit()
    finally:
        conn.close()
    info = client.get(f"/api/paths/{path_id}/next").json()
    assert info["reason"] == "review_due"
    assert info["lesson"]["id"] == first_id
    assert info["review_due_count"] == 2


def test_sources_json_multipart_list_and_delete(client):
    path = _create_path(client)
    path_id = path["id"]
    assert client.get(f"/api/paths/{path_id}/sources").json() == {"sources": []}
    pasted = client.post(
        f"/api/paths/{path_id}/sources",
        json={"title": "Appunti SQL", "content": SAMPLE_SOURCE},
    )
    assert pasted.status_code == 201
    source = pasted.json()
    assert source["title"] == "Appunti SQL"
    assert source["filename"] is None
    assert source["kind"] == "paste"
    assert source["chars"] == len(SAMPLE_SOURCE)
    assert source["chunks"] >= 1
    assert set(source) == {"id", "title", "filename", "kind", "created_at", "chars", "chunks"}

    uploaded = client.post(
        f"/api/paths/{path_id}/sources",
        files={"file": ("dispense.md", b"# Dispense\n\nContenuto abbastanza lungo per un chunk.", "text/markdown")},
    )
    assert uploaded.status_code == 201
    upload_summary = uploaded.json()
    assert upload_summary["title"] == "dispense"
    assert upload_summary["filename"] == "dispense.md"
    assert upload_summary["kind"] == "md"
    listing = client.get(f"/api/paths/{path_id}/sources").json()["sources"]
    assert len(listing) == 2
    assert {item["kind"] for item in listing} == {"paste", "md"}

    deleted = client.delete(f"/api/sources/{source['id']}")
    assert deleted.status_code == 200
    assert deleted.json() == {"deleted": True}
    assert client.delete(f"/api/sources/{source['id']}").status_code == 404
    assert len(client.get(f"/api/paths/{path_id}/sources").json()["sources"]) == 1


def test_sources_validation_errors(client):
    path = _create_path(client)
    path_id = path["id"]
    empty = client.post(f"/api/paths/{path_id}/sources", json={"content": "   "})
    assert empty.status_code == 422
    missing_content = client.post(f"/api/paths/{path_id}/sources", json={"title": "x"})
    assert missing_content.status_code == 422
    assert client.post("/api/paths/999/sources", json={"content": "ciao mondo"}).status_code == 404
    assert client.post("/api/paths/999/sources", files={"file": ("a.txt", b"ciao mondo", "text/plain")}).status_code == 404
    assert client.post(f"/api/paths/{path_id}/sources", json={"content": 123}).status_code == 422
    multipart_no_file = client.post(
        f"/api/paths/{path_id}/sources",
        files={"other": ("a.txt", b"contenuto lungo abbastanza", "text/plain")},
    )
    assert multipart_no_file.status_code == 422


def test_reviews_due_and_complete_endpoints(client):
    path = _create_path(client)
    path_id = path["id"]
    lesson_id = path["modules"][0]["lessons"][0]["id"]
    assert client.get(f"/api/paths/{path_id}/reviews/due").json() == {"due": []}
    assert client.post(f"/api/reviews/{lesson_id}/complete", json={"quality": 4}).status_code == 200
    conn = _db_conn(client)
    try:
        conn.execute("UPDATE reviews SET due_at = '2020-01-01T00:00:00+00:00' WHERE lesson_id = ?", (lesson_id,))
        conn.commit()
    finally:
        conn.close()
    due = client.get(f"/api/paths/{path_id}/reviews/due").json()["due"]
    assert len(due) == 1
    assert due[0]["lesson_id"] == lesson_id
    assert due[0]["title"] == "Lezione uno"
    completed = client.post(f"/api/reviews/{lesson_id}/complete", json={"quality": 5}).json()
    assert set(completed) == {"lesson_id", "due_at", "interval_days", "ease"}
    assert completed["lesson_id"] == lesson_id
    assert completed["interval_days"] == 6
    assert completed["ease"] > 2.5
    assert client.post(f"/api/reviews/{lesson_id}/complete", json={"quality": 6}).status_code == 422
    assert client.post(f"/api/reviews/{lesson_id}/complete", json={"quality": -1}).status_code == 422
    assert client.post("/api/reviews/999/complete", json={"quality": 3}).status_code == 404
    assert client.get(f"/api/paths/{path_id}/reviews/due").json() == {"due": []}


def test_dashboard_endpoint_shape_and_updates(client):
    path = _create_path(client)
    path_id = path["id"]
    lesson_id = path["modules"][0]["lessons"][0]["id"]
    empty = client.get(f"/api/paths/{path_id}/dashboard").json()
    assert empty["path_id"] == path_id
    assert empty["progress"] == {
        "done": 0,
        "total": 2,
        "pct": 0,
        "est_minutes": 40,
        "minutes_done": 0,
    }
    assert len(empty["activity"]) == 14
    assert set(empty["streak"]) == {"current", "best", "today_active"}
    assert empty["quiz"] == {"attempts": 0, "avg_pct": 0}
    assert empty["reviews"] == {"due": 0, "next_due": None}
    client.patch(f"/api/lessons/{lesson_id}", json={"status": "done"})
    dash = client.get(f"/api/paths/{path_id}/dashboard").json()
    assert dash["progress"]["done"] == 1
    assert dash["progress"]["pct"] == 50
    assert dash["progress"]["minutes_done"] == 15
    assert dash["streak"]["today_active"] is True
    assert dash["streak"]["current"] == 1
    assert dash["recent"][0]["type"] == "lesson_completed"
    assert dash["recent"][0]["label"] == "Completata: Lezione uno"
    assert dash["reviews"]["next_due"] is not None


def test_lesson_detail_patch_and_content_offline(client):
    path = _create_path(client)
    lesson_id = path["modules"][0]["lessons"][0]["id"]
    detail = client.get(f"/api/lessons/{lesson_id}").json()
    assert detail["id"] == lesson_id
    assert detail["path_id"] == path["id"]
    assert detail["module_id"] == path["modules"][0]["id"]
    assert detail["title"] == "Lezione uno"
    assert detail["objective"] == "Obiettivo uno della lezione."
    assert detail["content_md"] is None
    assert detail["content_engine"] is None
    assert detail["status"] == "todo"
    assert detail["est_minutes"] == 15
    assert detail["completed_at"] is None
    assert detail["has_quiz"] is False
    assert detail["messages"] == []
    assert detail["last_attempt"] is None

    patched = client.patch(f"/api/lessons/{lesson_id}", json={"status": "in_progress"})
    assert patched.status_code == 200
    assert patched.json()["status"] == "in_progress"
    assert client.patch(f"/api/lessons/{lesson_id}", json={"status": "boh"}).status_code == 422
    assert client.patch("/api/lessons/999", json={"status": "todo"}).status_code == 404
    assert client.get("/api/lessons/999").status_code == 404

    content = client.post(f"/api/lessons/{lesson_id}/content", json={})
    assert content.status_code == 200
    body = content.json()
    assert body["engine"] == "template"
    assert body["cached"] is False
    for section in ("## Obiettivo", "## In breve", "## Concetti chiave", "## Esempio pratico", "## Esercizio", "## Autoverifica"):
        assert section in body["content_md"]
    cached = client.post(f"/api/lessons/{lesson_id}/content").json()
    assert cached["cached"] is True
    assert cached["content_md"] == body["content_md"]
    forced = client.post(f"/api/lessons/{lesson_id}/content", json={"force": True}).json()
    assert forced["cached"] is False
    assert client.post("/api/lessons/999/content", json={}).status_code == 404


def test_lesson_content_ai_via_injected_client(tmp_path):
    fake = FakeLLM(responses=["## Obiettivo\nAI\n## In breve\nAI breve\n"])
    app = create_app(str(tmp_path / "ai.db"), llm_client=fake)
    with TestClient(app) as client:
        path = _create_path(client)
        lesson_id = path["modules"][0]["lessons"][0]["id"]
        result = client.post(f"/api/lessons/{lesson_id}/content", json={}).json()
        assert result["engine"] == "ai"
        assert result["cached"] is False
        assert result["content_md"].startswith("## Obiettivo\nAI")
        detail = client.get(f"/api/lessons/{lesson_id}").json()
        assert detail["content_engine"] == "ai"


def test_chat_endpoints_offline_and_messages(client):
    path = _create_path(client)
    path_id = path["id"]
    lesson_id = path["modules"][0]["lessons"][0]["id"]
    source = client.post(
        f"/api/paths/{path_id}/sources", json={"title": "Appunti", "content": SAMPLE_SOURCE}
    ).json()
    assert source["id"] > 0
    assert client.get(f"/api/lessons/{lesson_id}/messages").json() == {"messages": []}
    response = client.post(
        f"/api/lessons/{lesson_id}/chat",
        json={"message": "Come faccio una query sui ticket?"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["engine"] == "offline"
    assert body["reply"]["role"] == "assistant"
    assert body["reply"]["engine"] == "offline"
    assert "[fonte:" in body["reply"]["content"]
    assert body["reply"]["citations"]
    assert set(body["reply"]["citations"][0]) == {"source_id", "title", "heading", "snippet"}
    messages = client.get(f"/api/lessons/{lesson_id}/messages").json()["messages"]
    assert len(messages) == 2
    assert [m["role"] for m in messages] == ["user", "assistant"]
    assert messages[1]["citations"] == body["reply"]["citations"]
    assert client.post(f"/api/lessons/{lesson_id}/chat", json={"message": "   "}).status_code == 422
    assert client.post(f"/api/lessons/{lesson_id}/chat", json={}).status_code == 422
    assert client.post("/api/lessons/999/chat", json={"message": "ciao"}).status_code == 404
    assert client.get("/api/lessons/999/messages").status_code == 404
    detail = client.get(f"/api/lessons/{lesson_id}").json()
    assert len(detail["messages"]) == 2


def test_chat_ai_via_injected_client(tmp_path):
    fake = FakeLLM(responses=["Risposta AI"])
    app = create_app(str(tmp_path / "ai.db"), llm_client=fake)
    with TestClient(app) as client:
        path = _create_path(client)
        lesson_id = path["modules"][0]["lessons"][0]["id"]
        body = client.post(
            f"/api/lessons/{lesson_id}/chat", json={"message": "Spiegami la lezione"}
        ).json()
        assert body["engine"] == "ai"
        assert body["reply"]["content"] == "Risposta AI"
        assert body["reply"]["citations"] == []
        assert fake.calls[0][0] == "complete"


def test_quiz_endpoints_offline_409_and_ai_flow(tmp_path):
    # Offline -> 409 on quiz generation.
    offline_app = create_app(str(tmp_path / "offline.db"))
    with TestClient(offline_app) as client:
        path = _create_path(client)
        lesson_id = path["modules"][0]["lessons"][0]["id"]
        response = client.post(f"/api/lessons/{lesson_id}/quiz", json={})
        assert response.status_code == 409
        assert "detail" in response.json()
        assert client.post("/api/lessons/999/quiz", json={}).status_code == 404

    fake = FakeLLM(json_responses=[VALID_QUIZ, VALID_QUIZ])
    ai_app = create_app(str(tmp_path / "ai.db"), llm_client=fake)
    with TestClient(ai_app) as client:
        path = _create_path(client)
        lesson_id = path["modules"][0]["lessons"][0]["id"]
        created = client.post(f"/api/lessons/{lesson_id}/quiz", json={"num_questions": 4})
        assert created.status_code == 201
        quiz = created.json()
        assert quiz["lesson_id"] == lesson_id
        assert quiz["cached"] is False
        assert len(quiz["questions"]) == 4
        assert quiz["questions"][0]["answer_index"] == 0
        assert quiz["questions"][0]["options"] == ["A", "B", "C", "D"]
        cached = client.post(f"/api/lessons/{lesson_id}/quiz", json={}).json()
        assert cached["cached"] is True
        assert cached["quiz_id"] == quiz["quiz_id"]
        assert len(fake.calls) == 1
        forced = client.post(f"/api/lessons/{lesson_id}/quiz", json={"force": True}).json()
        assert forced["cached"] is False
        assert forced["quiz_id"] != quiz["quiz_id"]
        assert len(fake.calls) == 2

        detail = client.get(f"/api/lessons/{lesson_id}").json()
        assert detail["has_quiz"] is True

        # Grading via API (the lesson must be completed for the review to be scheduled).
        assert client.patch(f"/api/lessons/{lesson_id}", json={"status": "done"}).status_code == 200
        attempt = client.post(
            f"/api/quizzes/{quiz['quiz_id']}/attempt", json={"answers": [0, 1, 2, 0]}
        )
        assert attempt.status_code == 200
        result = attempt.json()
        assert result["score"] == 3
        assert result["total"] == 4
        assert result["pct"] == 75
        assert result["passed"] is True
        assert len(result["feedback"]) == 4
        assert result["review_due_at"] is not None
        detail = client.get(f"/api/lessons/{lesson_id}").json()
        assert detail["last_attempt"]["score"] == 3
        assert detail["last_attempt"]["total"] == 4
        assert detail["last_attempt"]["pct"] == 75
        assert set(detail["last_attempt"]) == {"score", "total", "pct", "created_at"}
        dash = client.get(f"/api/paths/{path['id']}/dashboard").json()
        assert dash["quiz"] == {"attempts": 1, "avg_pct": 75}
        # Validation errors.
        assert client.post(f"/api/quizzes/{quiz['quiz_id']}/attempt", json={"answers": [0]}).status_code == 422
        assert client.post("/api/quizzes/999/attempt", json={"answers": [0, 1, 2, 3]}).status_code == 404


def test_quiz_provider_error_returns_502(tmp_path):
    fake = FakeLLM(error=LLMError("provider down"))
    app = create_app(str(tmp_path / "ai.db"), llm_client=fake)
    with TestClient(app) as client:
        path = _create_path(client)
        lesson_id = path["modules"][0]["lessons"][0]["id"]
        response = client.post(f"/api/lessons/{lesson_id}/quiz", json={})
        assert response.status_code == 502
        assert "detail" in response.json()
