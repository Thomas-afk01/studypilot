"""Markdown plan parser and goal -> plan generation (AI with deterministic template fallback).

PlanDraft / ModuleDraft / LessonDraft are plain dataclasses. ``plan_from_goal(goal, client=None)``
accepts an optional LLM client (anything with ``configured`` and ``complete_json``); when the
client is missing, not configured, errors or returns an invalid plan, the deterministic
``template_plan(goal)`` is used with source_type ``goal_template``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from string import Template

from .llm import load_prompt

MAX_MODULES = 12
MAX_LESSONS_TOTAL = 60
MAX_NOTES_CHARS = 4000
MAX_TITLE_CHARS = 90
MAX_OBJECTIVE_CHARS = 180

_BULLET_RE = re.compile(r"^\s*(?:[-*]|\d+\.)\s+(.*)$")
_CHECKBOX_RE = re.compile(r"^\[[ xX]\]\s*")
_NUMBERING_RE = re.compile(r"^\s*\d+[.)]\s+")
_EST_RE = re.compile(r"(\d+)\s*(?:min(?:uti)?\b|')", re.IGNORECASE)
_SENTENCE_END_RE = re.compile(r"^(.*?[.!?])(?:\s|$)")


class PlanParseError(ValueError):
    """Raised when no module/lesson can be extracted from a Markdown plan."""


@dataclass
class LessonDraft:
    title: str
    objective: str
    notes_md: str = ""
    est_minutes: int = 20


@dataclass
class ModuleDraft:
    title: str
    description: str = ""
    est_minutes: int = 0
    lessons: list[LessonDraft] = field(default_factory=list)


@dataclass
class PlanDraft:
    title: str
    description: str = ""
    modules: list[ModuleDraft] = field(default_factory=list)


def _collapse(text: str) -> str:
    return " ".join(text.split())


def _truncate(text: str, limit: int) -> str:
    text = _collapse(text)
    if len(text) <= limit:
        return text
    cut = text[:limit]
    if " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    return cut.rstrip(" ,;:.-")


def _clean_lesson_title(raw: str) -> str:
    text = raw.replace("`", "").replace("**", "").replace("__", "").replace("*", "")
    text = _NUMBERING_RE.sub("", text)
    text = _collapse(text).strip(" -–—:;")
    return _truncate(text, MAX_TITLE_CHARS)


def _is_bullet_line(line: str) -> bool:
    return bool(_BULLET_RE.match(line))


def _first_sentence(text: str) -> str:
    collapsed = _collapse(text)
    if not collapsed:
        return ""
    match = _SENTENCE_END_RE.match(collapsed)
    if match:
        return match.group(1).strip()
    return collapsed.split(".")[0].strip() + ("." if "." in collapsed else "")


def _objective_from_body(body: str) -> str:
    lines = []
    for line in body.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or _is_bullet_line(line):
            continue
        lines.append(stripped)
    if not lines:
        return ""
    text = _collapse(" ".join(lines))
    sentence = _first_sentence(text)
    return _truncate(sentence or text, MAX_OBJECTIVE_CHARS)


def _extract_est_minutes(body: str) -> int:
    match = _EST_RE.search(body or "")
    if not match:
        return 20
    value = int(match.group(1))
    return max(5, min(180, value))


def _module_description(lines: list[str]) -> str:
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or _is_bullet_line(line):
            continue
        return _truncate(stripped, 300)
    return ""


def _split_bullet_text(text: str) -> str:
    return _CHECKBOX_RE.sub("", text.strip()).strip()


def _raw_structure(markdown: str) -> tuple[str | None, list[str], list[dict]]:
    """Scan markdown (ignoring fenced code) into title, front lines and raw modules."""
    title: str | None = None
    front_lines: list[str] = []
    raw_modules: list[dict] = []
    in_fence = False
    for line in markdown.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        stripped_left = line.lstrip()
        if stripped_left.startswith("```") or stripped_left.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if line.startswith("### "):
            if raw_modules:
                raw_modules[-1]["lessons"].append(
                    {"title": line[4:].strip(), "body_lines": []}
                )
            continue
        if line.startswith("## "):
            raw_modules.append(
                {"title": line[3:].strip(), "lines": [], "lessons": []}
            )
            continue
        if line.startswith("# "):
            if title is None:
                title = line[2:].strip()
            continue
        if raw_modules:
            module = raw_modules[-1]
            if module["lessons"]:
                module["lessons"][-1]["body_lines"].append(line)
            else:
                module["lines"].append(line)
        else:
            if title is not None:
                front_lines.append(line)
            elif line.strip():
                # Content before any title heading: treat as description preamble.
                front_lines.append(line)
    return title, front_lines, raw_modules


def _process_module(raw: dict) -> ModuleDraft:
    title = _collapse(raw["title"]) or "Modulo"
    lessons: list[LessonDraft] = []
    description = ""
    if raw["lessons"]:
        description = _module_description(raw["lines"])
        for raw_lesson in raw["lessons"]:
            body = "\n".join(raw_lesson["body_lines"]).strip()
            lesson_title = _clean_lesson_title(raw_lesson["title"]) or "Lezione"
            objective = _objective_from_body(body) or lesson_title
            lessons.append(
                LessonDraft(
                    title=lesson_title,
                    objective=objective,
                    notes_md=body[:MAX_NOTES_CHARS],
                    est_minutes=_extract_est_minutes(body),
                )
            )
    else:
        bullets: list[str] = []
        current_bullet: int | None = None
        for line in raw["lines"]:
            if not line.strip():
                current_bullet = None
                continue
            match = _BULLET_RE.match(line)
            if match:
                bullets.append(_split_bullet_text(match.group(1)))
                current_bullet = len(bullets) - 1
                continue
            if current_bullet is not None and line[:1].isspace():
                bullets[current_bullet] = f"{bullets[current_bullet]} {line.strip()}".strip()
                continue
            if description == "" and not line.lstrip().startswith("#"):
                description = _truncate(line.strip(), 300)
            current_bullet = None
        valid_bullets = [bullet for bullet in bullets if len(bullet.split()) >= 3]
        if valid_bullets:
            for bullet in valid_bullets:
                lesson_title = _clean_lesson_title(bullet) or "Lezione"
                objective = _truncate(_first_sentence(bullet) or bullet, MAX_OBJECTIVE_CHARS)
                lessons.append(
                    LessonDraft(
                        title=lesson_title,
                        objective=objective or lesson_title,
                        notes_md=bullet[:MAX_NOTES_CHARS],
                        est_minutes=_extract_est_minutes(bullet),
                    )
                )
        else:
            body = "\n".join(line for line in raw["lines"] if line.strip()).strip()
            lesson_title = _clean_lesson_title(title) or "Lezione"
            objective = _objective_from_body(body) or lesson_title
            lessons.append(
                LessonDraft(
                    title=lesson_title,
                    objective=objective,
                    notes_md=body[:MAX_NOTES_CHARS],
                    est_minutes=_extract_est_minutes(body),
                )
            )
    est_total = sum(lesson.est_minutes for lesson in lessons)
    return ModuleDraft(
        title=title, description=description, est_minutes=est_total, lessons=lessons
    )


def parse_markdown_plan(markdown: str, fallback_title: str | None = None) -> PlanDraft:
    """Parse a Markdown study plan into a PlanDraft following the contract rules."""
    if not isinstance(markdown, str):
        raise PlanParseError("Plan markdown must be a string")
    raw_title, front_lines, raw_modules = _raw_structure(markdown)
    title = _collapse(raw_title or "") or _collapse(fallback_title or "") or "Piano di studio"
    description = _collapse(" ".join(line.strip() for line in front_lines if line.strip()))
    description = _truncate(description, 600)

    modules: list[ModuleDraft] = []
    total_lessons = 0
    for raw in raw_modules:
        if len(modules) >= MAX_MODULES or total_lessons >= MAX_LESSONS_TOTAL:
            break
        module = _process_module(raw)
        if not module.lessons:
            continue
        room = MAX_LESSONS_TOTAL - total_lessons
        if len(module.lessons) > room:
            module.lessons = module.lessons[:room]
        module.est_minutes = sum(lesson.est_minutes for lesson in module.lessons)
        total_lessons += len(module.lessons)
        modules.append(module)

    if not modules:
        raise PlanParseError("No module could be extracted from the plan")
    return PlanDraft(title=title, description=description, modules=modules)


_LEAD_INTENT_RE = re.compile(
    r"^(?:per favore[,\s]+)?"
    r"(?:voglio|vorrei|mi piacerebbe|desidero|ho bisogno di|devo|intendo)\s+",
    re.IGNORECASE,
)
_LEARN_VERB_RE = re.compile(
    r"^(?:imparare|studiare|capire|approfondire|padroneggiare|migliorare|"
    r"esercitarmi su|esercitarmi con|learn|study|understand|master)\s+",
    re.IGNORECASE,
)
_USE_VERB_RE = re.compile(
    r"^(?:a\s+)?(?:usare|utilizzare|applicare|scrivere|programmare|analizzare|"
    r"leggere|parlare|fare|use|write|build)\s+",
    re.IGNORECASE,
)


def _extract_topic(goal: str) -> str:
    topic = _collapse(goal or "")
    if not topic:
        return "l'argomento"
    for _ in range(3):
        before = topic
        topic = _LEAD_INTENT_RE.sub("", topic)
        topic = _LEARN_VERB_RE.sub("", topic)
        topic = _USE_VERB_RE.sub("", topic)
        topic = topic.strip()
        if topic == before:
            break
    topic = topic.strip(" .,:;!?-")
    topic = _truncate(topic, 60) if topic else ""
    return topic or "l'argomento"


def template_plan(goal: str) -> PlanDraft:
    """Deterministic 5-module, 13-lesson plan built around the goal topic."""
    topic = _extract_topic(goal)
    description = f"Piano di studio generato automaticamente per l'obiettivo: {_collapse(goal)}"
    specs: list[tuple[str, str, list[tuple[str, str, int]]]] = [
        (
            f"Fondamenti di {topic}",
            f"Prima base su {topic}: a cosa serve, lessico essenziale e metodo di studio.",
            [
                (
                    f"Cos'è {topic} e perché conta",
                    f"Capire a cosa serve {topic} e in quali contesti si applica.",
                    20,
                ),
                (
                    f"Vocabolario essenziale di {topic}",
                    f"Fissare i termini chiave di {topic} con definizioni brevi e concrete.",
                    20,
                ),
                (
                    f"Come studiare {topic} con metodo",
                    f"Definire un metodo di studio realistico e sostenibile per {topic}.",
                    15,
                ),
            ],
        ),
        (
            f"Concetti chiave di {topic}",
            f"I principi portanti di {topic} e gli errori più comuni da evitare.",
            [
                (
                    f"I principi fondamentali di {topic}",
                    f"Individuare i principi che reggono {topic} e spiegarli con parole proprie.",
                    25,
                ),
                (
                    f"Come funziona {topic} in pratica",
                    f"Seguire un caso concreto dall'inizio alla fine per capire come funziona {topic}.",
                    25,
                ),
                (
                    f"Errori comuni quando si studia {topic}",
                    f"Riconoscere i fraintendimenti tipici su {topic} e come correggerli.",
                    20,
                ),
            ],
        ),
        (
            f"Pratica guidata con {topic}",
            f"Applicare {topic} in esercizi guidati di difficoltà crescente.",
            [
                (
                    f"Primo esercizio guidato su {topic}",
                    f"Eseguire passo per passo un primo esercizio su {topic}.",
                    30,
                ),
                (
                    f"Secondo esercizio guidato su {topic}",
                    f"Ripetere un esercizio su {topic} con meno indicazioni e verificarne l'esito.",
                    30,
                ),
                (
                    f"Risolvere un problema reale con {topic}",
                    f"Usare {topic} per risolvere un piccolo problema reale e documentare i passaggi.",
                    35,
                ),
            ],
        ),
        (
            f"Esercizi e autoverifica su {topic}",
            f"Mettere alla prova concretamente le conoscenze su {topic}.",
            [
                (
                    f"Esercizio pratico: applica {topic}",
                    f"Applicare {topic} a un caso nuovo senza guardare gli appunti.",
                    30,
                ),
                (
                    f"Autoverifica: verifica cosa hai imparato su {topic}",
                    f"Rispondere a domande di autoverifica su {topic} e colmare le lacune.",
                    25,
                ),
            ],
        ),
        (
            f"Progetto finale e ripasso di {topic}",
            f"Consolidare {topic} con un mini-progetto e un ripasso strutturato.",
            [
                (
                    f"Mini-progetto con {topic}",
                    f"Realizzare un piccolo progetto che dimostri di saper usare {topic}.",
                    45,
                ),
                (
                    f"Ripasso finale e piano di miglioramento per {topic}",
                    f"Ripassare i punti chiave di {topic} e pianificare i prossimi passi.",
                    30,
                ),
            ],
        ),
    ]
    modules = [
        ModuleDraft(
            title=module_title,
            description=module_description,
            est_minutes=sum(est for _, _, est in lesson_specs),
            lessons=[
                LessonDraft(
                    title=lesson_title,
                    objective=objective,
                    notes_md="",
                    est_minutes=est,
                )
                for lesson_title, objective, est in lesson_specs
            ],
        )
        for module_title, module_description, lesson_specs in specs
    ]
    return PlanDraft(title=f"Piano di studio: {topic}", description=description, modules=modules)


def _clamp_est(value: object, default: int = 20) -> int:
    if isinstance(value, bool) or value is None:
        return default
    try:
        number = int(round(float(value)))  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return default
    return max(5, min(180, number))


def _non_empty_string(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    text = value.strip()
    return text or None


def validate_ai_plan(data: object) -> PlanDraft | None:
    """Validate an AI-generated plan JSON payload; return None if invalid."""
    if not isinstance(data, dict):
        return None
    title = _non_empty_string(data.get("title"))
    if not title:
        return None
    raw_modules = data.get("modules")
    if not isinstance(raw_modules, list) or not (2 <= len(raw_modules) <= 8):
        return None
    description = data.get("description")
    description_text = description.strip() if isinstance(description, str) else ""
    modules: list[ModuleDraft] = []
    for raw_module in raw_modules:
        if not isinstance(raw_module, dict):
            return None
        module_title = _non_empty_string(raw_module.get("title"))
        if not module_title:
            return None
        raw_lessons = raw_module.get("lessons")
        if not isinstance(raw_lessons, list) or not (1 <= len(raw_lessons) <= 8):
            return None
        lessons: list[LessonDraft] = []
        for raw_lesson in raw_lessons:
            if not isinstance(raw_lesson, dict):
                return None
            lesson_title = _non_empty_string(raw_lesson.get("title"))
            objective = _non_empty_string(raw_lesson.get("objective"))
            if not lesson_title or not objective:
                return None
            lessons.append(
                LessonDraft(
                    title=_truncate(lesson_title, MAX_TITLE_CHARS),
                    objective=_truncate(objective, MAX_OBJECTIVE_CHARS),
                    notes_md="",
                    est_minutes=_clamp_est(raw_lesson.get("est_minutes"), 20),
                )
            )
        module_desc = raw_module.get("description")
        module_est = raw_module.get("est_minutes")
        est = (
            _clamp_est(module_est, sum(lesson.est_minutes for lesson in lessons))
            if module_est is not None
            else sum(lesson.est_minutes for lesson in lessons)
        )
        modules.append(
            ModuleDraft(
                title=module_title,
                description=module_desc.strip() if isinstance(module_desc, str) else "",
                est_minutes=est,
                lessons=lessons,
            )
        )
    return PlanDraft(title=title, description=description_text, modules=modules)


def plan_from_goal(goal: str, client: object | None = None) -> tuple[PlanDraft, str]:
    """Build a plan from a plain-language goal.

    Returns ``(draft, source_type)`` where source_type is ``goal_ai`` on a valid AI reply or
    ``goal_template`` when the deterministic template is used (no client, not configured,
    LLM error, or invalid payload).
    """
    goal_text = _collapse(goal or "")
    client_configured = client is not None and bool(getattr(client, "configured", True))
    if client_configured:
        try:
            prompt = Template(load_prompt("plan_from_goal.md")).safe_substitute(goal=goal_text)
            messages = [
                {"role": "system", "content": prompt},
                {
                    "role": "user",
                    "content": f"Obiettivo: {goal_text}\nGenera il piano di studio in JSON.",
                },
            ]
            data = client.complete_json(messages, temperature=0.5, max_tokens=2000)  # type: ignore[attr-defined]
            draft = validate_ai_plan(data)
            if draft is not None:
                return draft, "goal_ai"
        except Exception:
            # Any AI failure (including LLMError) degrades gracefully to the template.
            pass
    return template_plan(goal_text), "goal_template"
