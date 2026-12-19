# StudyPilot

**Plan-first AI study companion.** Give it a study plan (Markdown) or just a goal, and it
builds an ordered learning path, then walks you through it one lesson at a time: lesson
content, an AI tutor grounded on your own sources with citations, quizzes, spaced reviews
and a progress/streak dashboard.

> Built as a real tool for a real 14-day study plan — [`examples/operations-automation-study-plan.md`](examples/operations-automation-study-plan.md) —
> and designed so that it still works without any AI provider.

![Lezione con tutor e citazioni](docs/screenshots/lesson.png)

## Why another study app

NotebookLM-style tools start from documents and answer questions. StudyPilot starts from a
**plan**: a Markdown study plan (or a one-line goal) becomes modules → lessons, and the app
always offers exactly one next step — finish the current lesson, answer its quiz, review
what is due. Your sources are a **notebook** that grounds the tutor, not the product itself.
And it works **offline**: no key, no account, no cloud.

See [`docs/PRIOR-ART.md`](docs/PRIOR-ART.md) for what it borrows from NotebookLM, Open
Notebook, Aula, OpenTutor and the open-source study-planner ecosystem.

## Features

- **Path from a plan or a goal** — paste a Markdown study plan (`##` = module, `###` = lesson,
  bullets fall back to lessons) or type a goal: an AI drafts the plan, with a deterministic
  template fallback when no provider is configured.
- **Guided lesson flow** — one clear next step, lesson content with objectives, key points,
  example, exercise and self-check.
- **NotebookLM-style notebook** — upload or paste `.md` / `.txt` sources; chunks are
  retrieved with BM25 and cited as `[fonte: <title> § <heading>]`.
- **AI tutor chat** — per-lesson conversation with history, citation chips and a
  deterministic retrieval-based fallback when offline.
- **Quizzes** generated from the lesson, server-side grading, per-question feedback.
- **SM-2-lite spaced reviews** — completed lessons come back when due; quality 0–5 updates
  the interval and ease.
- **Dashboard** — progress, streak, 14-day activity heatmap, quiz average, recent activity.
- **Settings** — any OpenAI-compatible endpoint (OpenAI, OpenRouter, Groq, Together, local
  Ollama); the key stays in the local SQLite file and is only sent to the configured base URL.

### Offline vs AI

| Capability | No provider | With provider |
|---|---|---|
| Plan from Markdown | ✅ deterministic parser | ✅ same |
| Plan from a goal | ✅ built-in template | ✅ AI-drafted plan |
| Lesson content | ✅ structured template from the plan | ✅ AI-written, cached in the DB |
| Tutor chat | ✅ citations from your sources (BM25) | ✅ grounded AI tutor with citations |
| Quiz | — (explicit `409` + UI hint) | ✅ generated, graded, feedback |
| Progress, reviews, streak, dashboard | ✅ | ✅ |

## Screenshots

| Percorsi | Percorso |
|---|---|
| ![I tuoi percorsi](docs/screenshots/home.png) | ![Panoramica del percorso](docs/screenshots/path.png) |

| Lezione e tutor | Verifica |
|---|---|
| ![Lezione con tutor e citazioni](docs/screenshots/lesson.png) | ![Quiz con risultati e feedback](docs/screenshots/quiz.png) |

| Notebook | Dashboard |
|---|---|
| ![Notebook con le fonti](docs/screenshots/notebook.png) | ![Dashboard con statistiche e heatmap](docs/screenshots/dashboard.png) |

| Impostazioni | Vista mobile |
|---|---|
| ![Impostazioni del provider AI](docs/screenshots/settings.png) | ![Layout mobile a 390px](docs/screenshots/mobile.png) |

## Quickstart

Requires Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/Thomas-afk01/studypilot.git
cd studypilot
uv sync --extra dev
uv run studypilot --seed-demo
# open http://127.0.0.1:8000
```

`--seed-demo` loads the bundled sample study plan (7 modules, 25 lessons on operations and
payroll automation), attaches the three starter sources, and seeds a little history so the
dashboard is alive.

Optional AI provider — configure it from **Impostazioni** or with environment variables:

```bash
export STUDY_PILOT_BASE_URL="https://api.openai.com/v1"   # or http://localhost:11434/v1 for Ollama
export STUDY_PILOT_MODEL="gpt-4o-mini"                    # or llama3.1 for Ollama
export STUDY_PILOT_API_KEY="sk-..."                       # not needed for Ollama
```

Other commands:

```bash
uv run studypilot --help                      # --host --port --db --seed-demo
uv run pytest -o addopts="" -q                # 139 tests, no network
uv run ruff check .
```

## How it works

```
                 ┌─────────────── FastAPI (JSON API + one HTML shell) ───────────────┐
 Markdown plan ─►│ planner.py   parse_markdown_plan()  /  plan_from_goal() + template │─► paths
 or a goal       │                                                                   │   modules
                 │ notebook.py  ingest → chunks → BM25 index → top-k retrieval         │   lessons
 .md / .txt ────►│ tutor.py     lesson content, grounded chat, quiz gen/grade        │
                 │ progress.py  status, events, SM-2 reviews, streak, dashboard       │
                 │ llm.py       OpenAI-compatible /chat/completions + JSON repair    │
                 └──────────────────────────────┬────────────────────────────────────┘
                                                │ SQLite (one file)
                                      ┌─────────▼─────────┐
                                      │ web/ index.html   │
                                      │ app.js + style.css│  hash router, vanilla JS, no build
                                      └───────────────────┘
```

- **Grounded answers**: sources are split on Markdown headings into ~900-char chunks; BM25
  (k1=1.5, b=0.75, IT+EN stopwords) retrieves the top 4 for each question; the tutor is told
  to cite them inline and the API returns the same snippets as `citations`.
- **Deterministic first**: plan parsing, template lessons, offline tutor, reviews, streak
  and dashboard never depend on a model. The LLM is optional and every AI call has a
  fallback or an explicit error.
- **SM-2 lite**: quality < 3 resets the interval to 1 day; 1 → 1, 2 → 6, then
  `round(interval × ease)`; ease updates with the classic SM-2 formula (floor 1.3).
- **JSON repair**: if the model replies with malformed JSON, the client sends one repair
  message and retries once before failing.

Full contract (schema, endpoints, algorithms, JSON shapes) in
[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md); frontend spec in
[`docs/UI-SPEC.md`](docs/UI-SPEC.md).

## API at a glance

`GET /api/health` · `GET|PUT /api/settings` · `GET|POST /api/paths` · `GET|DELETE /api/paths/{id}`
· `GET /api/paths/{id}/next` · `GET /api/paths/{id}/dashboard` · `GET|POST /api/paths/{id}/sources`
· `DELETE /api/sources/{id}` · `GET /api/paths/{id}/reviews/due` · `POST /api/reviews/{lesson_id}/complete`
· `GET|PATCH /api/lessons/{id}` · `POST /api/lessons/{id}/content` · `GET /api/lessons/{id}/messages`
· `POST /api/lessons/{id}/chat` · `POST /api/lessons/{id}/quiz` · `POST /api/quizzes/{quiz_id}/attempt`

## Tests

139 pytest tests, no network: `fastapi.testclient.TestClient` on temporary SQLite files, a
fake LLM client, every API route happy path + error paths, parser/template planner, BM25
ranking, JSON repair, SM-2 math, streak boundaries, seed demo. CI runs ruff + pytest on
Python 3.11, 3.12 and 3.13.

## Roadmap

- PDF and web-page sources; embeddings retrieval as an option.
- Anki-compatible export and a printable study sheet.
- Weekly study calendar (export `.ics`).
- Flashcards generated from quiz mistakes.
- Optional multi-user mode with a proper auth layer.

Deliberately not built yet: audio overviews, accounts, cloud sync. Each addition has to
earn its complexity.

## License

MIT
