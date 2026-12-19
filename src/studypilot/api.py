"""FastAPI application factory, HTML shell route and the JSON API (prefix /api).

``create_app(db_path, llm_client=None)``: pass a tmp SQLite path in tests and optionally an
injected fake LLM client (anything with ``configured``, ``complete``, ``complete_json``).
When ``llm_client`` is None each request resolves a real client from DB/env settings.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import __version__, config, db, llm, notebook, planner, progress, tutor

WEB_DIR = Path(__file__).resolve().parent / "web"
TEMPLATES_DIR = WEB_DIR / "templates"
STATIC_DIR = WEB_DIR / "static"


class PathCreate(BaseModel):
    title: str | None = None
    goal: str | None = None
    plan_markdown: str | None = None
    use_ai: bool = True


class SettingsUpdate(BaseModel):
    base_url: str | None = None
    model: str | None = None
    api_key: str | None = None
    provider: str | None = None


class LessonUpdate(BaseModel):
    status: str = Field(pattern="^(todo|in_progress|done)$")


class ContentRequest(BaseModel):
    force: bool = False


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)


class QuizRequest(BaseModel):
    num_questions: int = 4
    force: bool = False


class AttemptRequest(BaseModel):
    answers: list[int]


class ReviewCompleteRequest(BaseModel):
    quality: int = Field(ge=0, le=5)


def get_conn(request: Request) -> Iterator[sqlite3.Connection]:
    conn = db.connect(request.app.state.db_path)
    try:
        yield conn
    finally:
        conn.close()


Conn = Annotated[sqlite3.Connection, Depends(get_conn)]


def _run(fn, *args, **kwargs):
    """Call a backend function and translate domain errors into HTTP errors."""
    try:
        return fn(*args, **kwargs)
    except (tutor.AIUnavailable, llm.LLMNotConfigured) as exc:
        raise HTTPException(status_code=409, detail="AI provider not configured") from exc
    except llm.LLMError as exc:
        raise HTTPException(status_code=502, detail=f"AI provider error: {exc}") from exc
    except (notebook.NotebookError, planner.PlanParseError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc).strip("'")) from exc


def _load_path(conn: sqlite3.Connection, path_id: int) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM paths WHERE id = ?", (path_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Path not found")
    return row


def _load_lesson(conn: sqlite3.Connection, lesson_id: int) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM lessons WHERE id = ?", (lesson_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Lesson not found")
    return row


def _load_source(conn: sqlite3.Connection, source_id: int) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM sources WHERE id = ?", (source_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Source not found")
    return row


def _path_detail(conn: sqlite3.Connection, path_id: int) -> dict:
    row = _load_path(conn, path_id)
    module_rows = conn.execute(
        "SELECT * FROM modules WHERE path_id = ? ORDER BY position, id", (path_id,)
    ).fetchall()
    lesson_rows = conn.execute(
        "SELECT * FROM lessons WHERE path_id = ? ORDER BY position, id", (path_id,)
    ).fetchall()
    lessons_by_module: dict[int, list[dict]] = {}
    for lesson in lesson_rows:
        lessons_by_module.setdefault(int(lesson["module_id"]), []).append(
            {
                "id": lesson["id"],
                "position": lesson["position"],
                "title": lesson["title"],
                "objective": lesson["objective"],
                "status": lesson["status"],
                "est_minutes": lesson["est_minutes"],
                "completed_at": lesson["completed_at"],
            }
        )
    modules = [
        {
            "id": module["id"],
            "position": module["position"],
            "title": module["title"],
            "description": module["description"],
            "est_minutes": module["est_minutes"],
            "lessons": lessons_by_module.get(int(module["id"]), []),
        }
        for module in module_rows
    ]
    prog = progress.path_progress(conn, path_id)
    next_info = progress.next_lesson(conn, path_id)
    next_lesson = next_info["lesson"]
    return {
        "id": row["id"],
        "title": row["title"],
        "goal": row["goal"],
        "description": row["description"],
        "source_type": row["source_type"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "modules": modules,
        "progress": {
            "done": prog["done"],
            "total": prog["total"],
            "pct": prog["pct"],
            "est_minutes": prog["est_minutes"],
        },
        "next_lesson_id": next_lesson["id"] if next_lesson else None,
    }


def create_app(db_path: str | None = None, *, llm_client: object | None = None) -> FastAPI:
    """Create the StudyPilot FastAPI app with schema initialised at db_path."""
    resolved_db = config.resolve_db_path(db_path)
    db.init_db(resolved_db)
    app = FastAPI(title="StudyPilot", version=__version__)
    app.state.db_path = resolved_db
    app.state.llm_client = llm_client
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    @app.get("/", include_in_schema=False)
    def index_page() -> FileResponse:
        return FileResponse(TEMPLATES_DIR / "index.html", media_type="text/html")

    @app.get("/api/health")
    def health(conn: Conn) -> dict:
        settings = config.resolve_settings(conn)
        return {
            "status": "ok",
            "version": __version__,
            "name": "studypilot",
            "ai": {
                "configured": settings.configured,
                "provider": settings.provider,
                "model": settings.model,
            },
        }

    @app.get("/api/settings")
    def get_settings(conn: Conn) -> dict:
        return config.settings_payload(conn)

    @app.put("/api/settings")
    def put_settings(
        payload: SettingsUpdate, conn: Conn
    ) -> dict:
        data = {field: getattr(payload, field) for field in payload.model_fields_set}
        config.update_settings(conn, data)
        return config.settings_payload(conn)

    @app.get("/api/paths")
    def list_paths(conn: Conn) -> dict:
        rows = conn.execute(
            "SELECT p.*, "
            "(SELECT COUNT(*) FROM lessons l WHERE l.path_id = p.id) AS lesson_count, "
            "(SELECT COUNT(*) FROM lessons l WHERE l.path_id = p.id AND l.status = 'done') "
            "AS done_count "
            "FROM paths p ORDER BY p.id DESC"
        ).fetchall()
        paths = []
        for row in rows:
            lesson_count = int(row["lesson_count"])
            done_count = int(row["done_count"])
            pct = round(100 * done_count / lesson_count) if lesson_count else 0
            paths.append(
                {
                    "id": row["id"],
                    "title": row["title"],
                    "goal": row["goal"],
                    "source_type": row["source_type"],
                    "created_at": row["created_at"],
                    "lesson_count": lesson_count,
                    "done_count": done_count,
                    "pct": pct,
                }
            )
        return {"paths": paths}

    @app.post("/api/paths", status_code=201)
    def create_path(
        payload: PathCreate,
        request: Request,
        conn: Conn,
    ) -> dict:
        title = (payload.title or "").strip() or None
        goal = (payload.goal or "").strip() or None
        plan_markdown = payload.plan_markdown or ""
        if plan_markdown.strip():
            draft = _run(planner.parse_markdown_plan, plan_markdown, title)
            source_type = "plan_md"
        elif goal:
            client = None
            if payload.use_ai:
                client = request.app.state.llm_client
                if client is None:
                    client = config.make_llm_client(conn)
            draft, source_type = planner.plan_from_goal(goal, client=client)
            if title:
                draft.title = title
        else:
            raise HTTPException(status_code=422, detail="Provide plan_markdown or goal")
        path_id = db.insert_plan_draft(
            conn, draft, source_type=source_type, goal=goal, now=db.utcnow()
        )
        return _path_detail(conn, path_id)

    @app.get("/api/paths/{path_id}")
    def get_path(path_id: int, conn: Conn) -> dict:
        return _path_detail(conn, path_id)

    @app.delete("/api/paths/{path_id}")
    def delete_path(path_id: int, conn: Conn) -> dict:
        _load_path(conn, path_id)
        conn.execute("DELETE FROM events WHERE path_id = ?", (path_id,))
        conn.execute("DELETE FROM paths WHERE id = ?", (path_id,))
        conn.commit()
        return {"deleted": True}

    @app.get("/api/paths/{path_id}/next")
    def get_next(path_id: int, conn: Conn) -> dict:
        _load_path(conn, path_id)
        return progress.next_lesson(conn, path_id)

    @app.get("/api/paths/{path_id}/sources")
    def get_sources(path_id: int, conn: Conn) -> dict:
        _load_path(conn, path_id)
        return {"sources": notebook.list_sources(conn, path_id)}

    @app.post("/api/paths/{path_id}/sources", status_code=201)
    async def add_source(
        path_id: int,
        request: Request,
        conn: Conn,
    ) -> dict:
        _load_path(conn, path_id)
        content_type = request.headers.get("content-type", "")
        filename: str | None = None
        raw_title = None
        content: str | None = None
        kind: str
        if content_type.startswith("multipart/form-data") or content_type.startswith(
            "application/x-www-form-urlencoded"
        ):
            try:
                form = await request.form()
            except Exception as exc:
                raise HTTPException(status_code=422, detail="Invalid multipart form") from exc
            upload = form.get("file")
            if upload is None or not hasattr(upload, "read"):
                raise HTTPException(status_code=422, detail="Multipart field 'file' is required")
            raw = await upload.read()
            try:
                content = raw.decode("utf-8-sig")
            except UnicodeDecodeError as exc:
                raise HTTPException(status_code=422, detail="File must be UTF-8 text") from exc
            filename = getattr(upload, "filename", None) or "sorgente.txt"
            raw_title = form.get("title")
            kind = notebook.kind_from_filename(filename)
        else:
            try:
                data = await request.json()
            except Exception as exc:
                raise HTTPException(status_code=422, detail="Invalid JSON body") from exc
            if not isinstance(data, dict):
                raise HTTPException(status_code=422, detail="Invalid JSON body")
            content = data.get("content")
            filename = data.get("filename")
            raw_title = data.get("title")
            if filename and not isinstance(filename, str):
                raise HTTPException(status_code=422, detail="filename must be a string")
            kind = notebook.kind_from_filename(filename) if filename else "paste"
        title = (str(raw_title).strip() if raw_title else "") or (
            Path(filename).stem if filename else ""
        ) or "Appunti"
        source_id = _run(
            notebook.add_source,
            conn,
            path_id,
            title=title,
            content=content,
            kind=kind,
            filename=filename,
        )
        return notebook.source_summary(conn, source_id) or {}

    @app.delete("/api/sources/{source_id}")
    def delete_source(source_id: int, conn: Conn) -> dict:
        _load_source(conn, source_id)
        notebook.delete_source(conn, source_id)
        return {"deleted": True}

    @app.get("/api/paths/{path_id}/dashboard")
    def get_dashboard(path_id: int, conn: Conn) -> dict:
        _load_path(conn, path_id)
        return progress.dashboard(conn, path_id)

    @app.get("/api/paths/{path_id}/reviews/due")
    def get_due_reviews(path_id: int, conn: Conn) -> dict:
        _load_path(conn, path_id)
        return {"due": progress.due_reviews(conn, path_id)}

    @app.post("/api/reviews/{lesson_id}/complete")
    def complete_review(
        lesson_id: int,
        payload: ReviewCompleteRequest,
        conn: Conn,
    ) -> dict:
        _load_lesson(conn, lesson_id)
        return _run(progress.complete_review, conn, lesson_id, payload.quality)

    @app.get("/api/lessons/{lesson_id}")
    def get_lesson(lesson_id: int, conn: Conn) -> dict:
        row = _load_lesson(conn, lesson_id)
        has_quiz = (
            conn.execute(
                "SELECT 1 FROM quizzes WHERE lesson_id = ? LIMIT 1", (lesson_id,)
            ).fetchone()
            is not None
        )
        attempt = conn.execute(
            "SELECT score, total, created_at FROM quiz_attempts WHERE lesson_id = ? "
            "ORDER BY id DESC LIMIT 1",
            (lesson_id,),
        ).fetchone()
        last_attempt = None
        if attempt is not None:
            total = int(attempt["total"])
            last_attempt = {
                "score": int(attempt["score"]),
                "total": total,
                "pct": round(100 * int(attempt["score"]) / total) if total else 0,
                "created_at": attempt["created_at"],
            }
        return {
            "id": row["id"],
            "path_id": row["path_id"],
            "module_id": row["module_id"],
            "title": row["title"],
            "objective": row["objective"],
            "notes_md": row["notes_md"],
            "content_md": row["content_md"],
            "content_engine": row["content_engine"],
            "status": row["status"],
            "est_minutes": row["est_minutes"],
            "completed_at": row["completed_at"],
            "has_quiz": has_quiz,
            "messages": tutor.list_messages(conn, lesson_id),
            "last_attempt": last_attempt,
        }

    @app.patch("/api/lessons/{lesson_id}")
    def patch_lesson(
        lesson_id: int,
        payload: LessonUpdate,
        conn: Conn,
    ) -> dict:
        _load_lesson(conn, lesson_id)
        return _run(progress.set_lesson_status, conn, lesson_id, payload.status)

    @app.post("/api/lessons/{lesson_id}/content")
    def lesson_content(
        lesson_id: int,
        request: Request,
        conn: Conn,
        payload: ContentRequest | None = None,
    ) -> dict:
        _load_lesson(conn, lesson_id)
        force = bool(payload.force) if payload is not None else False
        return _run(
            tutor.generate_lesson_content,
            conn,
            lesson_id,
            force=force,
            client=request.app.state.llm_client,
        )

    @app.get("/api/lessons/{lesson_id}/messages")
    def get_messages(lesson_id: int, conn: Conn) -> dict:
        _load_lesson(conn, lesson_id)
        return {"messages": tutor.list_messages(conn, lesson_id)}

    @app.post("/api/lessons/{lesson_id}/chat")
    def lesson_chat(
        lesson_id: int,
        payload: ChatRequest,
        request: Request,
        conn: Conn,
    ) -> dict:
        _load_lesson(conn, lesson_id)
        return _run(
            tutor.chat,
            conn,
            lesson_id,
            payload.message,
            client=request.app.state.llm_client,
        )

    @app.post("/api/lessons/{lesson_id}/quiz", status_code=201)
    def lesson_quiz(
        lesson_id: int,
        request: Request,
        conn: Conn,
        payload: QuizRequest | None = None,
    ) -> dict:
        _load_lesson(conn, lesson_id)
        num_questions = payload.num_questions if payload is not None else 4
        force = payload.force if payload is not None else False
        return _run(
            tutor.generate_quiz,
            conn,
            lesson_id,
            num_questions=num_questions,
            force=force,
            client=request.app.state.llm_client,
        )

    @app.post("/api/quizzes/{quiz_id}/attempt")
    def quiz_attempt(
        quiz_id: int,
        payload: AttemptRequest,
        conn: Conn,
    ) -> dict:
        return _run(tutor.grade_attempt, conn, quiz_id, payload.answers)

    return app
