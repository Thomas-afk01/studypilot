"""Lesson content, grounded tutor chat and quiz generation/grading.

AI functions accept an optional ``client`` (anything with ``configured``, ``complete`` and
``complete_json``); when omitted, a client is built from the resolved DB/env settings.
Fake clients are used in tests and injected from the FastAPI app.
"""

from __future__ import annotations

import json
import re
import sqlite3
from string import Template

from . import config, db, notebook, progress
from .llm import LLMError, load_prompt


class AIUnavailable(Exception):
    """Raised when an AI-only feature (quiz generation) has no configured provider."""


OFFLINE_HEADER = "Modalità offline: nessun provider AI configurato, rispondo con le tue fonti."
OFFLINE_CONFIGURE_HINT = (
    "Per risposte generate e adattive configura un provider AI in Impostazioni oppure con le "
    "variabili d'ambiente STUDY_PILOT_BASE_URL, STUDY_PILOT_MODEL e STUDY_PILOT_API_KEY."
)
QUIZ_RETRY_PROMPT = (
    "La risposta precedente non rispettava lo schema richiesto: servono esattamente "
    "{num_questions} domande, ognuna con question, 4 opzioni non vuote, answer_index tra 0 e 3 "
    "e explanation. Rispondi SOLO con il JSON corretto."
)

_BULLET_LINE_RE = re.compile(r"^\s*(?:[-*]|\d+[.)])\s+(.*)$")


def _is_configured(client: object | None) -> bool:
    return client is not None and bool(getattr(client, "configured", True))


def _resolve_client(conn: sqlite3.Connection, client: object | None) -> object:
    if client is not None:
        return client
    return config.make_llm_client(conn)


def _lesson_context(conn: sqlite3.Connection, lesson_id: int) -> sqlite3.Row:
    row = conn.execute(
        "SELECT l.*, m.title AS module_title, p.title AS path_title "
        "FROM lessons l JOIN modules m ON m.id = l.module_id "
        "JOIN paths p ON p.id = l.path_id WHERE l.id = ?",
        (lesson_id,),
    ).fetchone()
    if row is None:
        raise KeyError(f"Lesson {lesson_id} not found")
    return row


def _collapse(text: str) -> str:
    return " ".join((text or "").split())


def _truncate(text: str, limit: int) -> str:
    text = _collapse(text)
    if len(text) <= limit:
        return text
    cut = text[:limit]
    if " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    return cut.rstrip(" ,;:.-")


def _extract_bullets(notes: str) -> list[str]:
    bullets = []
    for line in (notes or "").splitlines():
        match = _BULLET_LINE_RE.match(line)
        if match:
            text = match.group(1).strip().replace("**", "").replace("`", "").strip()
            if text:
                bullets.append(text)
    return bullets


def _notes_paragraph(notes: str) -> str:
    lines = []
    for line in (notes or "").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if _BULLET_LINE_RE.match(line):
            continue
        lines.append(stripped)
    return _collapse(" ".join(lines))


def template_lesson_content(
    lesson: object, module_title: str = "", path_title: str = ""
) -> str:
    """Deterministic six-section lesson body used offline or as AI fallback."""
    if isinstance(lesson, sqlite3.Row):
        data = dict(lesson)
    elif isinstance(lesson, dict):
        data = lesson
    else:
        data = {
            "title": getattr(lesson, "title", "Lezione"),
            "objective": getattr(lesson, "objective", ""),
            "notes_md": getattr(lesson, "notes_md", ""),
        }
    title = _collapse(str(data.get("title") or "Lezione"))
    objective = _collapse(str(data.get("objective") or "")) or f"Comprendere «{title}»."
    notes = str(data.get("notes_md") or "").strip()

    paragraph = _notes_paragraph(notes)
    if paragraph:
        in_breve = _truncate(paragraph, 500)
    elif notes:
        in_breve = _truncate(notes, 500)
    else:
        in_breve = f"In questa lezione studierai «{title}»: {objective}"

    bullets = _extract_bullets(notes)
    key_points = [_truncate(bullet, 220) for bullet in bullets[:5]]
    if len(key_points) < 3 and not bullets and paragraph:
        sentences = [part.strip() for part in re.split(r"(?<=[.!?])\s+", paragraph) if part.strip()]
        key_points = [_truncate(sentence, 180) for sentence in sentences[:4]]
    generic_points = [
        f"Definisci con parole tue il concetto principale di «{title}».",
        f"Spiega perché «{title}» è importante per il tuo obiettivo di studio.",
        f"Trova un esempio concreto di «{title}» nella tua esperienza.",
        f"Annota un dubbio su «{title}» da chiarire con il tutor.",
    ]
    for point in generic_points:
        if len(key_points) >= 3:
            break
        if point not in key_points:
            key_points.append(point)
    key_points = key_points[:5]

    key_points_md = "\n".join(f"- {point}" for point in key_points)
    esempio = (
        f"Applica «{title}» a un caso concreto del tuo lavoro o di un tuo progetto: "
        "descrivi input, passaggi e risultato atteso in 5 righe."
    )
    esercizio = (
        f"Scrivi in 3–5 righe come spiegheresti «{title}» a un collega, poi confronta la tua "
        "risposta con i concetti chiave."
    )
    answer_two = " ".join(key_points[:2]) if key_points else objective
    return (
        "## Obiettivo\n"
        f"{objective}\n\n"
        "## In breve\n"
        f"{in_breve}\n\n"
        "## Concetti chiave\n"
        f"{key_points_md}\n\n"
        "## Esempio pratico\n"
        f"{esempio}\n\n"
        "## Esercizio\n"
        f"{esercizio}\n\n"
        "## Autoverifica\n"
        f"1. Qual è l'idea principale di «{title}»?\n"
        "2. Quali sono due concetti chiave da ricordare?\n"
        f"3. Come applicheresti «{title}» in un caso reale?\n\n"
        "<details>\n"
        "<summary>Risposte</summary>\n\n"
        f"1. {objective}\n"
        f"2. {answer_two}\n"
        f"3. {esempio}\n\n"
        "</details>\n"
    )


def _format_sources(chunks: list[notebook.RetrievedChunk]) -> str:
    if not chunks:
        return "Nessuna fonte caricata nel notebook per questo percorso."
    lines = []
    for index, chunk in enumerate(chunks, 1):
        lines.append(
            f"[{index}] fonte: {chunk.title} § {chunk.heading}\n{_truncate(chunk.text, 900)}"
        )
    return "\n\n".join(lines)


def generate_lesson_content(
    conn: sqlite3.Connection,
    lesson_id: int,
    *,
    force: bool = False,
    client: object | None = None,
    now: str | None = None,
) -> dict:
    """Return (and cache) the lesson content, using AI when configured else the template."""
    row = _lesson_context(conn, lesson_id)
    if row["content_md"] and not force:
        return {
            "content_md": row["content_md"],
            "engine": row["content_engine"],
            "cached": True,
        }
    chunks = notebook.retrieve(
        conn,
        int(row["path_id"]),
        f"{row['title']} {row['objective'] or ''}",
        k=3,
    )
    resolved_client = _resolve_client(conn, client)
    content: str = ""
    engine = "template"
    if _is_configured(resolved_client):
        try:
            prompt = Template(load_prompt("lesson_content.md")).safe_substitute(
                path_title=row["path_title"],
                module_title=row["module_title"],
                lesson_title=row["title"],
                objective=row["objective"] or "",
                notes=row["notes_md"] or "",
                sources=_format_sources(chunks),
            )
            messages = [
                {"role": "system", "content": prompt},
                {"role": "user", "content": "Scrivi la lezione in Markdown."},
            ]
            candidate = resolved_client.complete(  # type: ignore[attr-defined]
                messages, json_mode=False, temperature=0.5, max_tokens=2000
            )
            candidate = (candidate or "").strip()
            if candidate and "## " in candidate:
                content = candidate
                engine = "ai"
        except Exception:
            content = ""
            engine = "template"
    if not content:
        content = template_lesson_content(
            row, module_title=row["module_title"], path_title=row["path_title"]
        )
        engine = "template"
    now_iso = now or db.utcnow()
    conn.execute(
        "UPDATE lessons SET content_md = ?, content_engine = ?, updated_at = ? WHERE id = ?",
        (content, engine, now_iso, lesson_id),
    )
    conn.commit()
    return {"content_md": content, "engine": engine, "cached": False}


def _offline_answer(
    lesson: sqlite3.Row, chunks: list[notebook.RetrievedChunk]
) -> tuple[str, list[dict]]:
    used = chunks[:2]
    if used:
        lines = [OFFLINE_HEADER, "", "Dalle tue fonti:"]
        for index, chunk in enumerate(used, 1):
            lines.append(
                f"{index}. [fonte: {chunk.title} § {chunk.heading}] {chunk.snippet}"
            )
        lines.extend(["", OFFLINE_CONFIGURE_HINT])
        content = "\n".join(lines)
    else:
        lines = [
            OFFLINE_HEADER,
            "",
            "Non ho trovato passaggi rilevanti nelle tue fonti per questa domanda.",
        ]
        if lesson["objective"]:
            lines.append(f"Rileggi la lezione «{lesson['title']}»: {lesson['objective']}")
        lines.extend(["", OFFLINE_CONFIGURE_HINT])
        content = "\n".join(lines)
    citations = [
        {
            "source_id": chunk.source_id,
            "title": chunk.title,
            "heading": chunk.heading,
            "snippet": chunk.snippet,
        }
        for chunk in used
    ]
    return content, citations


def _message_dict(row: sqlite3.Row) -> dict:
    try:
        citations = json.loads(row["citations_json"] or "[]")
    except (ValueError, TypeError):
        citations = []
    return {
        "id": row["id"],
        "role": row["role"],
        "content": row["content"],
        "citations": citations,
        "engine": row["engine"],
        "created_at": row["created_at"],
    }


def list_messages(conn: sqlite3.Connection, lesson_id: int) -> list[dict]:
    rows = conn.execute(
        "SELECT * FROM messages WHERE lesson_id = ? ORDER BY id", (lesson_id,)
    ).fetchall()
    return [_message_dict(row) for row in rows]


def chat(
    conn: sqlite3.Connection,
    lesson_id: int,
    message: str,
    *,
    client: object | None = None,
    now: str | None = None,
) -> dict:
    """Persist the user message and answer grounded on retrieved sources (AI or offline)."""
    message = (message or "").strip()
    if not message:
        raise ValueError("message is required")
    lesson = _lesson_context(conn, lesson_id)
    path_id = int(lesson["path_id"])
    now_iso = now or db.utcnow()

    cur = conn.execute(
        "INSERT INTO messages (path_id, lesson_id, role, content, citations_json, engine, "
        "created_at) VALUES (?, ?, 'user', ?, '[]', NULL, ?)",
        (path_id, lesson_id, message, now_iso),
    )
    user_message_id = int(cur.lastrowid)
    progress.add_event(
        conn, "chat_message", path_id=path_id, lesson_id=lesson_id, created_at=now_iso
    )
    conn.commit()

    chunks = notebook.retrieve(
        conn, path_id, f"{message} {lesson['title']}", k=4
    )
    history_rows = conn.execute(
        "SELECT role, content FROM messages WHERE lesson_id = ? AND id < ? "
        "ORDER BY id DESC LIMIT 6",
        (lesson_id, user_message_id),
    ).fetchall()
    history = [{"role": row["role"], "content": row["content"]} for row in reversed(history_rows)]

    resolved_client = _resolve_client(conn, client)
    all_citations = [
        {
            "source_id": chunk.source_id,
            "title": chunk.title,
            "heading": chunk.heading,
            "snippet": chunk.snippet,
        }
        for chunk in chunks
    ]
    engine = "offline"
    reply_content = ""
    citations = all_citations
    if _is_configured(resolved_client):
        try:
            lesson_body = lesson["content_md"] or lesson["notes_md"] or ""
            prompt = Template(load_prompt("tutor_chat.md")).safe_substitute(
                lesson_title=lesson["title"],
                objective=lesson["objective"] or "",
                lesson_content=lesson_body[:5000],
                sources=_format_sources(chunks),
            )
            ai_messages: list[dict[str, str]] = [{"role": "system", "content": prompt}]
            ai_messages.extend(history)
            ai_messages.append({"role": "user", "content": message})
            candidate = resolved_client.complete(  # type: ignore[attr-defined]
                ai_messages, json_mode=False, temperature=0.3, max_tokens=900
            )
            candidate = (candidate or "").strip()
            if candidate:
                reply_content = candidate
                engine = "ai"
                citations = all_citations
            else:
                raise LLMError("Empty AI reply")
        except Exception:
            reply_content = ""
            engine = "offline"
    if engine == "offline":
        reply_content, citations = _offline_answer(lesson, chunks)

    citations_json = json.dumps(citations, ensure_ascii=False)
    cur = conn.execute(
        "INSERT INTO messages (path_id, lesson_id, role, content, citations_json, engine, "
        "created_at) VALUES (?, ?, 'assistant', ?, ?, ?, ?)",
        (path_id, lesson_id, reply_content, citations_json, engine, now_iso),
    )
    assistant_id = int(cur.lastrowid)
    conn.commit()
    reply = {
        "id": assistant_id,
        "role": "assistant",
        "content": reply_content,
        "citations": citations,
        "engine": engine,
        "created_at": now_iso,
    }
    return {"reply": reply, "engine": engine}


def validate_quiz_payload(data: object, num_questions: int) -> list[dict] | None:
    """Validate the quiz JSON shape; returns normalised questions or None."""
    if not isinstance(data, dict):
        return None
    raw_questions = data.get("questions")
    if not isinstance(raw_questions, list) or len(raw_questions) != num_questions:
        return None
    questions: list[dict] = []
    for raw in raw_questions:
        if not isinstance(raw, dict):
            return None
        question = raw.get("question")
        options = raw.get("options")
        answer_index = raw.get("answer_index")
        explanation = raw.get("explanation")
        if not isinstance(question, str) or not question.strip():
            return None
        if not isinstance(options, list) or len(options) != 4:
            return None
        if not all(isinstance(option, str) and option.strip() for option in options):
            return None
        if isinstance(answer_index, bool) or not isinstance(answer_index, int):
            return None
        if not (0 <= answer_index <= 3):
            return None
        if not isinstance(explanation, str):
            return None
        questions.append(
            {
                "question": question.strip(),
                "options": [option.strip() for option in options],
                "answer_index": answer_index,
                "explanation": explanation.strip(),
            }
        )
    return questions


def generate_quiz(
    conn: sqlite3.Connection,
    lesson_id: int,
    *,
    num_questions: int = 4,
    force: bool = False,
    client: object | None = None,
    now: str | None = None,
) -> dict:
    """Generate (or reuse) a multiple-choice quiz for a lesson."""
    lesson = _lesson_context(conn, lesson_id)
    try:
        num = int(num_questions)
    except (TypeError, ValueError):
        num = 4
    num = max(2, min(10, num))

    existing = conn.execute(
        "SELECT * FROM quizzes WHERE lesson_id = ? ORDER BY id DESC LIMIT 1", (lesson_id,)
    ).fetchone()
    if existing is not None and not force:
        try:
            questions = json.loads(existing["questions_json"])
        except (ValueError, TypeError):
            questions = []
        if questions:
            return {
                "quiz_id": existing["id"],
                "lesson_id": lesson_id,
                "questions": questions,
                "cached": True,
            }

    resolved_client = _resolve_client(conn, client)
    if not _is_configured(resolved_client):
        raise AIUnavailable("AI provider not configured")

    chunks = notebook.retrieve(
        conn,
        int(lesson["path_id"]),
        f"{lesson['title']} {lesson['objective'] or ''}",
        k=3,
    )
    lesson_body = lesson["content_md"] or lesson["notes_md"] or lesson["objective"] or ""
    prompt = Template(load_prompt("quiz.md")).safe_substitute(
        lesson_title=lesson["title"],
        objective=lesson["objective"] or "",
        lesson_content=lesson_body[:5000],
        sources=_format_sources(chunks),
        num_questions=str(num),
    )
    messages: list[dict[str, str]] = [
        {"role": "system", "content": prompt},
        {"role": "user", "content": f"Genera {num} domande a risposta multipla in JSON."},
    ]
    questions: list[dict] | None = None
    for attempt in range(2):
        data = resolved_client.complete_json(  # type: ignore[attr-defined]
            messages, temperature=0.4, max_tokens=1800
        )
        questions = validate_quiz_payload(data, num)
        if questions is not None:
            break
        if attempt == 0:
            messages = [
                *messages,
                {
                    "role": "assistant",
                    "content": json.dumps(data, ensure_ascii=False)[:4000],
                },
                {"role": "user", "content": QUIZ_RETRY_PROMPT.format(num_questions=num)},
            ]
    if questions is None:
        raise LLMError("Invalid quiz payload from LLM")
    now_iso = now or db.utcnow()
    cur = conn.execute(
        "INSERT INTO quizzes (lesson_id, path_id, questions_json, created_at) "
        "VALUES (?, ?, ?, ?)",
        (
            lesson_id,
            int(lesson["path_id"]),
            json.dumps(questions, ensure_ascii=False),
            now_iso,
        ),
    )
    quiz_id = int(cur.lastrowid)
    conn.commit()
    return {"quiz_id": quiz_id, "lesson_id": lesson_id, "questions": questions, "cached": False}


def grade_attempt(
    conn: sqlite3.Connection,
    quiz_id: int,
    answers: list[int],
    *,
    now: str | None = None,
) -> dict:
    """Grade a quiz attempt, persist it and reschedule the lesson review."""
    row = conn.execute("SELECT * FROM quizzes WHERE id = ?", (quiz_id,)).fetchone()
    if row is None:
        raise KeyError(f"Quiz {quiz_id} not found")
    try:
        questions = json.loads(row["questions_json"] or "[]")
    except (ValueError, TypeError):
        questions = []
    total = len(questions)
    if not isinstance(answers, (list, tuple)):
        raise ValueError("answers must be a list of integers")
    if len(answers) != total:
        raise ValueError(f"Expected {total} answers, got {len(answers)}")
    clean_answers: list[int] = []
    for answer in answers:
        if isinstance(answer, bool) or not isinstance(answer, int):
            raise ValueError("answers must be integers")
        clean_answers.append(answer)
    score = sum(
        1
        for index, question in enumerate(questions)
        if clean_answers[index] == question.get("answer_index")
    )
    pct = round(100 * score / total) if total else 0
    passed = pct >= 70
    feedback = []
    for index, question in enumerate(questions):
        correct_index = question.get("answer_index")
        given = clean_answers[index]
        feedback.append(
            {
                "index": index,
                "question": question.get("question", ""),
                "given": given,
                "correct": given == correct_index,
                "correct_index": correct_index,
                "explanation": question.get("explanation", ""),
            }
        )
    now_iso = now or db.utcnow()
    lesson_id = int(row["lesson_id"])
    path_id = int(row["path_id"])
    conn.execute(
        "INSERT INTO quiz_attempts (quiz_id, lesson_id, path_id, answers_json, score, total, "
        "created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            quiz_id,
            lesson_id,
            path_id,
            json.dumps(clean_answers),
            score,
            total,
            now_iso,
        ),
    )
    progress.add_event(
        conn, "quiz_attempt", path_id=path_id, lesson_id=lesson_id, created_at=now_iso
    )
    conn.commit()
    lesson_row = conn.execute("SELECT status FROM lessons WHERE id = ?", (lesson_id,)).fetchone()
    lesson_done = lesson_row is not None and lesson_row["status"] == "done"
    review_due_at: str | None = None
    if lesson_done:
        if passed:
            review = progress.review_schedule_pass(conn, lesson_id, now=now_iso)
        else:
            review = progress.review_schedule_fail(conn, lesson_id, now=now_iso)
        review_due_at = review["due_at"]
    return {
        "score": score,
        "total": total,
        "pct": pct,
        "passed": passed,
        "feedback": feedback,
        "review_due_at": review_due_at,
    }
