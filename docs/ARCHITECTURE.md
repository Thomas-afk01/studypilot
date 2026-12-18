# StudyPilot — architecture & build contract

> Plan-first AI study companion. This document is the source of truth for the backend API,
> database schema, AI contract and frontend views. Keep it in sync when the code changes.

## 1. Product in one paragraph

You give StudyPilot a **study plan** (a Markdown file, like `examples/operations-automation-study-plan.md`)
or just a **goal** in plain language ("voglio imparare SQL per analisi operativa"). StudyPilot
turns it into an ordered learning path (modules → lessons), then guides you one lesson at a
time: it writes the lesson, opens a **tutor chat** grounded on your own sources with
citations, quizzes you, schedules reviews, and shows your progress and streak. An AI provider
is optional: without one the app still works (deterministic plan, template lessons and a
retrieval-based tutor).

## 2. Principles

- **Local-first**: one SQLite file, no accounts, no external services required.
- **Plan-first**: every path is an ordered list of modules and lessons; the UI always offers
  exactly one "next step".
- **Grounded**: sources are chunked and retrieved with BM25; tutor answers cite them
  NotebookLM-style (`[fonte: <title> § <heading>]`). No embeddings, no vector DB, deterministic.
- **Provider-agnostic AI**: any OpenAI-compatible `/chat/completions` endpoint (OpenAI,
  OpenRouter, Groq, Together, local Ollama at `http://localhost:11434/v1`). The API key is
  read from the environment or from the local DB settings; it is never sent anywhere except
  the configured base URL and is never returned in full by the API.
- **Graceful offline**: every AI feature has either a deterministic fallback or an explicit
  `409` ("AI provider not configured") — never a silent failure.
- **Boring tech**: FastAPI + plain SQLite (no ORM) + a single HTML shell with vanilla JS/CSS,
  no build step, no CDN, no external fonts.

## 3. Repository layout

```
src/studypilot/
  __init__.py            # __version__
  __main__.py            # python -m studypilot
  cli.py                 # studypilot [--host] [--port] [--db] [--seed-demo]
  config.py              # settings resolution: env vars + DB settings
  db.py                  # sqlite3 connection helper, schema, migrations
  planner.py             # markdown plan parser; goal -> plan (AI + template fallback)
  notebook.py            # sources: ingest, chunk, BM25 index, retrieve
  llm.py                 # LLMClient (OpenAI-compatible), JSON parse/repair, errors
  tutor.py               # lesson content, tutor chat, quiz generation & grading
  progress.py            # lesson status, events, streak, dashboard, SM-2 reviews
  seed.py                # --seed-demo: example Operations path + sources
  api.py                 # FastAPI app factory, page routes, JSON API
  prompts/               # *.md system prompts (package data)
  web/templates/index.html
  web/static/app.js
  web/static/style.css
tests/                   # pytest (no network)
examples/                # operations-automation-study-plan.md + sample sources
docs/                    # ARCHITECTURE.md, PRIOR-ART.md
```

`STUDY_PILOT_DB` (env) or `--db` selects the SQLite file; default `./studypilot.db`.
`create_app(db_path: str | None = None)` is the app factory; tests pass a `tmp_path` DB.

## 4. Database schema (SQLite)

All timestamps are ISO-8601 UTC strings (`2026-12-17T15:04:05+00:00`). Foreign keys ON
(`PRAGMA foreign_keys = ON`).

```sql
paths(id INTEGER PK, title TEXT NOT NULL, goal TEXT, description TEXT,
      source_type TEXT NOT NULL CHECK(source_type IN ('plan_md','goal_ai','goal_template')),
      created_at TEXT NOT NULL, updated_at TEXT NOT NULL)

modules(id INTEGER PK, path_id INTEGER NOT NULL REFERENCES paths(id) ON DELETE CASCADE,
        position INTEGER NOT NULL, title TEXT NOT NULL, description TEXT,
        est_minutes INTEGER NOT NULL DEFAULT 0)

lessons(id INTEGER PK, module_id INTEGER NOT NULL REFERENCES modules(id) ON DELETE CASCADE,
        path_id INTEGER NOT NULL REFERENCES paths(id) ON DELETE CASCADE,
        position INTEGER NOT NULL, title TEXT NOT NULL, objective TEXT,
        notes_md TEXT,               -- raw excerpt from the plan, used by fallback + AI
        content_md TEXT,             -- generated lesson body, cached
        content_engine TEXT,         -- 'ai' | 'template' | NULL
        status TEXT NOT NULL DEFAULT 'todo' CHECK(status IN ('todo','in_progress','done')),
        est_minutes INTEGER NOT NULL DEFAULT 20,
        completed_at TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL)

sources(id INTEGER PK, path_id INTEGER NOT NULL REFERENCES paths(id) ON DELETE CASCADE,
        title TEXT NOT NULL, filename TEXT, kind TEXT NOT NULL CHECK(kind IN ('md','txt','paste')),
        content TEXT NOT NULL, created_at TEXT NOT NULL)

chunks(id INTEGER PK, source_id INTEGER NOT NULL REFERENCES sources(id) ON DELETE CASCADE,
       path_id INTEGER NOT NULL REFERENCES paths(id) ON DELETE CASCADE,
       position INTEGER NOT NULL, heading TEXT, text TEXT NOT NULL)

messages(id INTEGER PK, path_id INTEGER NOT NULL REFERENCES paths(id) ON DELETE CASCADE,
         lesson_id INTEGER REFERENCES lessons(id) ON DELETE SET NULL,
         role TEXT NOT NULL CHECK(role IN ('user','assistant')),
         content TEXT NOT NULL, citations_json TEXT NOT NULL DEFAULT '[]',
         engine TEXT, created_at TEXT NOT NULL)

quizzes(id INTEGER PK, lesson_id INTEGER NOT NULL REFERENCES lessons(id) ON DELETE CASCADE,
        path_id INTEGER NOT NULL REFERENCES paths(id) ON DELETE CASCADE,
        questions_json TEXT NOT NULL, created_at TEXT NOT NULL)

quiz_attempts(id INTEGER PK, quiz_id INTEGER NOT NULL REFERENCES quizzes(id) ON DELETE CASCADE,
              lesson_id INTEGER NOT NULL, path_id INTEGER NOT NULL,
              answers_json TEXT NOT NULL, score INTEGER NOT NULL, total INTEGER NOT NULL,
              created_at TEXT NOT NULL)

reviews(lesson_id INTEGER PK REFERENCES lessons(id) ON DELETE CASCADE,
        path_id INTEGER NOT NULL REFERENCES paths(id) ON DELETE CASCADE,
        due_at TEXT NOT NULL, interval_days INTEGER NOT NULL DEFAULT 1,
        ease REAL NOT NULL DEFAULT 2.5, repetitions INTEGER NOT NULL DEFAULT 0,
        last_reviewed_at TEXT)

events(id INTEGER PK, type TEXT NOT NULL, path_id INTEGER, lesson_id INTEGER,
       created_at TEXT NOT NULL)
       -- types: lesson_completed, lesson_reopened, quiz_attempt, review_completed, chat_message

settings(key TEXT PRIMARY KEY, value TEXT NOT NULL)
```

Indexes: `modules(path_id)`, `lessons(path_id)`, `lessons(module_id)`, `chunks(path_id,
source_id)`, `messages(path_id, lesson_id)`, `events(created_at)`.

## 5. Configuration & AI provider

Resolution order for `base_url`, `model`, `api_key`:

1. `settings` table (set from the UI / `PUT /api/settings`) — empty string means "unset".
2. Environment: `STUDY_PILOT_BASE_URL`, `STUDY_PILOT_MODEL`, `STUDY_PILOT_API_KEY`.
3. Defaults: `https://api.openai.com/v1`, `gpt-4o-mini`, no key.

`provider` is derived: `"ollama"` when the base URL host is `localhost`/`127.0.0.1` or the
port is 11434, otherwise `"openai_compatible"`; `None` when no base URL is configured.

**Configured** means: `base_url` set AND (`api_key` non-empty OR provider is `ollama`).
Note: with no env and no settings, `base_url` defaults to OpenAI but there is no key, so
`configured == False`. `GET /api/health` and `GET /api/settings` report this.

`llm.LLMClient.complete(messages, *, json_mode=False, temperature=0.4, max_tokens=1200) -> str`

- `POST {base_url}/chat/completions` with `model`, `messages`, `temperature`, `max_tokens`,
  `Authorization: Bearer <key>` (omitted for ollama), `response_format={"type":"json_object"}`
  when `json_mode` (omit if the provider errors? keep simple: send it).
- `httpx.Client`, timeout 60 s, no streaming. One retry on HTTP 429/5xx with 0.5 s backoff.
- Raises `LLMNotConfigured` when not configured, `LLMError` on transport/HTTP/parse errors.
- `complete_json(messages, ...)` parses the first JSON object in the reply; on parse failure
  sends one repair message (`"La risposta precedente non era JSON valido: ... Rispondi SOLO
  con il JSON richiesto."`) and retries once; then raises `LLMError`.

Prompts live in `src/studypilot/prompts/*.md` and use `string.Template` placeholders
(`$goal`, `$title`, ...). Prompt texts are in Italian (the learner is Italian); code,
identifiers, API errors and README are in English unless specified.

## 6. Deterministic algorithms

### 6.1 Markdown plan parser (`planner.parse_markdown_plan(markdown, fallback_title) -> PlanDraft`)

1. Title: first `# ` heading; else `fallback_title`; else `"Piano di studio"`.
2. Ignore fenced code blocks. Lines with `## ` start a **module**. `### ` inside a module
   starts a **lesson** (its title, and its content until the next `###`/`##` is `notes_md`).
3. If a module has no `###` sub-headings: lines starting with `- `, `* ` or `1. ` (also
   stripping `- [ ] ` / `- [x] ` checkboxes) become lessons; a bullet is skipped if shorter
   than 3 words. The first line of the module (if it is a short paragraph, not a bullet)
   becomes the module description. If there are no bullets, the module becomes one lesson.
4. Lesson title cleanup: strip markdown emphasis/backticks, drop a leading `N.` numbering,
   truncate to 90 chars at a word boundary. Lesson `objective`: first sentence of the
   lesson body that is not a heading/list, truncated to 180 chars; else the title.
5. `notes_md`: the raw lesson body, capped at 4000 chars. `est_minutes`: first `N min` or
   `N'` in the body, clamped 5..180, else 20. Module `est_minutes` = sum of its lessons.
6. Cap: max 12 modules, max 60 lessons total (extras dropped).
7. Return a `PlanDraft(title, description, modules=[ModuleDraft(title, description,
   est_minutes, lessons=[LessonDraft(title, objective, notes_md, est_minutes)])])`.
   Raise `PlanParseError` if no module could be extracted.

### 6.2 Goal → plan (`planner.plan_from_goal(goal, client=None) -> (PlanDraft, source_type)`)

- If an LLM client is configured: `prompts/plan_from_goal.md` → JSON
  `{"title": str, "description": str, "modules": [{"title": str, "description": str,
  "est_minutes": int, "lessons": [{"title": str, "objective": str, "est_minutes": int}]}]}`.
  Validate: 2..8 modules, 1..8 lessons each, non-empty strings, clamp `est_minutes`;
  invalid → template fallback with `source_type='goal_template'`.
- Template fallback (`planner.template_plan(goal)`): 5 modules, 2–3 lessons each, built
  around the topic words extracted from the goal: Fondamenti; Concetti chiave; Pratica
  guidata; Esercizi e autoverifica; Progetto finale e ripasso. Lessons have concrete titles
  that include the topic (e.g. "Esercizio pratico: applica <topic>") and a 1-sentence
  objective. Lesson totals 12–14, est_minutes 15–45. Deterministic.

### 6.3 Notebook chunking & retrieval (`notebook.py`)

- Ingest text: normalise newlines, cap 512 KB, reject empty (422). `kind` from extension:
  `.md`/`.markdown` → `md`, `.txt` → `txt`, pasted text → `paste`.
- Chunking: split on Markdown headings (`#`..`####`), keep a heading path string
  (e.g. `"6. Payroll italiano / Cedolino"`); split long sections into ~900-char chunks with
  ~120-char overlap on sentence/word boundaries; drop chunks < 20 chars. Store `position`
  sequentially per source.
- Tokenisation: lowercase, regex `[0-9a-zàâäéèêëìîïíòôöùûüç]+`, strip a small IT+EN
  stopword list (articles, prepositions, "che", "per", "con", "the", "and", ...).
- `BM25Index(chunks)` with k1=1.5, b=0.75 over tokenised `heading + text`; `search(query,
  k=4) -> list[RetrievedChunk(source_id, title, heading, text, score)]`, only score > 0,
  deterministic tie-break by position. Snippet = ≤ 280 chars window around the first
  matching token. Retrieval is always filtered by `path_id`.

### 6.4 Lesson content (`tutor.generate_lesson_content`)

- If `lessons.content_md` exists and `force` is false → return cached (`cached=True`).
- AI: `prompts/lesson_content.md` with path title, module, lesson title, objective,
  notes_md, plus top-3 retrieved chunks if sources exist. Expected Markdown with sections:
  `## Obiettivo`, `## In breve`, `## Concetti chiave`, `## Esempio pratico`, `## Esercizio`,
  `## Autoverifica` (3 questions, answers in a `<details>` block). `content_engine='ai'`.
- Fallback template (`tutor.template_lesson_content`): always the same six sections:
  objective; "In breve" from notes_md or a generic sentence; 3–5 key points derived from
  bullets/notes (or generic study prompts); "Esempio pratico" prompt to apply the concept;
  an exercise; 3 self-check questions. `content_engine='template'`. Deterministic.
- Persist `content_md`, `content_engine`, bump `updated_at`.

### 6.5 Tutor chat (`tutor.chat`)

1. Persist the user message (`messages`, event `chat_message`).
2. Retrieve top-4 chunks for the path (query = user message + lesson title).
3. AI path: system prompt `prompts/tutor_chat.md` (Italian tutor; Socratic; concise;
   structured; cite sources as `[fonte: <title> § <heading>]`; if the answer is not in the
   sources, say so and reason from the lesson; never invent citations) + context
   (lesson title/objective/content_md truncated 5000 chars; retrieved snippets with ids) +
   last 6 messages of this lesson.
4. Offline path: build a deterministic answer from the retrieved chunks/lesson content:
   "Modalità offline: nessun provider AI configurato, rispondo con le tue fonti." + up to 2
   snippets, or a short explanation of how to configure the provider (Settings or env vars).
5. Citations: for each retrieved chunk included in the context (or used by the offline
   answer) return `{source_id, title, heading, snippet}`; AI answers keep the same list
   (the prompt tells the model to reference them inline).
6. Persist the assistant message with `citations_json` and `engine` (`ai`|`offline`).
   Return `{"reply": {...}, "engine": "ai"|"offline"}`.

### 6.6 Quiz (`tutor.generate_quiz`, `tutor.grade_attempt`)

- Requires a configured AI provider: if not configured raise `AIUnavailable` → route 409.
- Reuse the existing quiz for the lesson unless `force=true`.
- Prompt `prompts/quiz.md` → JSON `{"questions": [{"question": str, "options": [4 strings],
  "answer_index": 0..3, "explanation": str}]}`; request `num_questions` (default 4, clamp
  2..10); validate and on mismatch retry once; failure → `LLMError` → route 502.
- `grade_attempt`: score = number of exact `answer_index` matches; `pct = round(100*score/total)`;
  `passed = pct >= 70`; `feedback` = per-question explanation; record `quiz_attempts` +
  event `quiz_attempt`; review scheduling: if passed → `review_schedule_pass`, else
  `review_schedule_fail` (see 6.7).

### 6.7 Progress, reviews (SM-2 lite), streak (`progress.py`)

- `PATCH status`: `todo→in_progress→done` allowed transitions (reopening allowed). When a
  lesson becomes `done`: `completed_at=now`, event `lesson_completed`, upsert review with
  `due_at=now+1 day, interval=1, ease=2.5, repetitions=0`. When reopened: clear
  `completed_at`, delete review, event `lesson_reopened`.
- SM-2 lite: `quality` in 0..5. If `quality < 3`: repetitions=0, interval=1. Else
  repetitions+1: 1→1 day, 2→6 days, else `round(interval * ease)`. Ease update:
  `ease = max(1.3, ease + (0.1 - (5-q)*(0.08 + (5-q)*0.02)))`. `due_at = now + interval days`,
  `last_reviewed_at = now`, event `review_completed`. `review_schedule_pass(lesson_id)` uses
  q=5 if interval was 1 (first pass), q=4 after; `review_schedule_fail` uses q=2.
- `next_lesson(path_id)`: `in_progress` lesson with lowest `(module.position, lesson.position)`,
  else due review (if any) and then the first `todo` lesson in order, else `None`.
- Streak: distinct local calendar dates (Europe/Rome server local time) with ≥1 event;
  `current` = consecutive days ending today, or ending yesterday if there is no event today
  (so the streak is not lost before you study); `best` = longest run; `activity` = last 14
  days `[{date, count}]` oldest → newest.
- Dashboard: progress (`done`, `total`, `pct`, `est_minutes`, `minutes_done` = sum of
  est_minutes of done lessons), streak, activity, quiz (`attempts`, `avg_pct`), reviews
  (`due` count, `next_due`), `recent` (last 8 events with a human label).

## 7. JSON API (prefix `/api`)

Errors: FastAPI default `{"detail": "..."}`; `404` unknown id, `422` validation,
`409` AI not configured (quiz), `502` AI provider failure.

| Method | Path | Body / notes | Response |
|---|---|---|---|
| GET | `/api/health` | — | `{status:"ok", version, name:"studypilot", ai:{configured, provider, model}}` |
| GET | `/api/settings` | — | `{base_url, model, api_key_set, provider, configured, env_override:{...bool}, source:"db"\|"env"\|"default"}` |
| PUT | `/api/settings` | `{base_url?, model?, api_key?, provider?}` (`api_key:""` keep, `null` clear) | same as GET |
| GET | `/api/paths` | — | `{paths:[{id,title,goal,source_type,created_at,lesson_count,done_count,pct}]}` |
| POST | `/api/paths` | `{title?, goal?, plan_markdown?, use_ai?=true}` | `201` path detail |
| GET | `/api/paths/{id}` | — | path detail (below) |
| DELETE | `/api/paths/{id}` | — | `{deleted:true}` |
| GET | `/api/paths/{id}/next` | — | `{lesson: lesson-summary\|null, reason:"in_progress"\|"review_due"\|"next_todo"\|"all_done", review_due_count}` |
| GET | `/api/paths/{id}/sources` | — | `{sources:[{id,title,filename,kind,created_at,chars,chunks}]}` |
| POST | `/api/paths/{id}/sources` | multipart `file` OR JSON `{title?, content, filename?}` | `201` source summary |
| DELETE | `/api/sources/{id}` | — | `{deleted:true}` |
| GET | `/api/paths/{id}/dashboard` | — | dashboard (below) |
| GET | `/api/paths/{id}/reviews/due` | — | `{due:[{lesson_id,title,due_at,interval_days}]}` |
| POST | `/api/reviews/{lesson_id}/complete` | `{quality: 0..5}` | `{lesson_id, due_at, interval_days, ease}` |
| GET | `/api/lessons/{id}` | — | lesson detail (below) |
| PATCH | `/api/lessons/{id}` | `{status}` | lesson summary |
| POST | `/api/lessons/{id}/content` | `{force?:false}` | `{content_md, engine, cached}` |
| GET | `/api/lessons/{id}/messages` | — | `{messages:[{id,role,content,citations,engine,created_at}]}` |
| POST | `/api/lessons/{id}/chat` | `{message}` | `{reply:{id,role:"assistant",content,citations,engine,created_at}, engine}` |
| POST | `/api/lessons/{id}/quiz` | `{num_questions?:4, force?:false}` | `201 {quiz_id, lesson_id, questions, cached}` |
| POST | `/api/quizzes/{quiz_id}/attempt` | `{answers:[int...]}` | `{score,total,pct,passed,feedback,review_due_at}` |

**Path detail**

```json
{"id":1,"title":"...","goal":"...","description":"...","source_type":"plan_md",
 "created_at":"...","updated_at":"...",
 "modules":[{"id":1,"position":0,"title":"...","description":"...","est_minutes":60,
   "lessons":[{"id":1,"position":0,"title":"...","objective":"...","status":"todo",
               "est_minutes":20,"completed_at":null}]}],
 "progress":{"done":0,"total":14,"pct":0,"est_minutes":320},
 "next_lesson_id":1}
```

**Lesson detail**

```json
{"id":1,"path_id":1,"module_id":1,"title":"...","objective":"...","notes_md":"...",
 "content_md":"...|null","content_engine":"ai|template|null","status":"todo",
 "est_minutes":20,"completed_at":null,"has_quiz":false,
 "messages":[{"id":1,"role":"assistant","content":"...","citations":[{"source_id":1,
   "title":"...","heading":"...","snippet":"..."}],"engine":"ai","created_at":"..."}],
 "last_attempt":{"score":3,"total":4,"pct":75,"created_at":"..."} }
```

**Dashboard**

```json
{"path_id":1,
 "progress":{"done":3,"total":14,"pct":21,"est_minutes":320,"minutes_done":75},
 "streak":{"current":2,"best":4,"today_active":true},
 "activity":[{"date":"2026-12-04","count":0}],
 "quiz":{"attempts":2,"avg_pct":78},
 "reviews":{"due":1,"next_due":"2026-12-18T08:00:00+00:00"},
 "recent":[{"type":"lesson_completed","label":"Completata: ...","lesson_id":3,"created_at":"..."}]}
```

**Quiz questions** returned to the client include `answer_index` and `explanation` (it is a
single-learner local app; grading happens server-side on `/attempt`).

## 8. Pages & frontend

- `GET /` → `index.html` (single shell, hash router in `app.js`; no build step, no CDN,
  system fonts, CSS variables, light/dark via `prefers-color-scheme` + toggle).
- Routes: `#/` (paths list + "Nuovo percorso" wizard), `#/path/{id}` (overview: progress,
  continue CTA, modules/lessons accordion, due reviews), `#/lesson/{id}` (lesson content,
  complete button, tutor chat panel with citations, quiz card, review buttons),
  `#/notebook/{id}` (sources list, upload/paste, delete), `#/dashboard/{id}` (stats,
  activity heatmap, recent activity), `#/settings` (AI provider form + status).
- Design: clean, calm, "study desk" feel; sidebar with path navigation; responsive down to
  380 px; accessible focus states; markdown rendering is a tiny safe renderer (headings,
  lists, bold/italic, code, tables optional, `<details>`); all user/AI text escaped, no
  `innerHTML` of raw HTML except the sanitised markdown output.
- Language of the UI: Italian (the learner is Italian). Code comments/README in English.

## 9. CLI

`studypilot [--host 127.0.0.1] [--port 8000] [--db PATH] [--seed-demo]` → runs uvicorn.
`--seed-demo` creates (idempotently, skipped if a path with the same title exists) the
sample "Operations & Payroll Automation" path from `examples/operations-automation-study-plan.md`, attaches
`examples/sources/*.md` as notebook sources, generates template lesson content for the first
lesson and marks the first two lessons done with events spread over the past days so the
dashboard looks alive. Deterministic given `--today`.

## 10. Quality bar

- `uv run ruff check .` clean; `uv run pytest -q` green on Python 3.11/3.12/3.13.
- Tests never touch the network: use temporary SQLite files, `fastapi.testclient.TestClient`,
  and a fake LLM client / `httpx.MockTransport`.
- Minimum coverage of backend tests: parser rules, template planner, chunking + BM25
  ranking, LLM client (JSON repair, errors, not configured), tutor offline + AI with fake,
  quiz validation + grading, review math, streak boundaries (today/yesterday/gap), and every
  API route happy path + main error paths.
