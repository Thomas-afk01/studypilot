# StudyPilot

**Plan-first AI study companion.** Give it a study plan (Markdown) or just a goal, and it
builds an ordered learning path, then walks you through it one lesson at a time: lesson
content, an AI tutor grounded on your own sources with citations, quizzes, spaced reviews
and a progress/streak dashboard.

> Built as a real tool for a real 14-day study plan — `examples/operations-automation-study-plan.md` — and
> designed so that it still works without any AI provider.

## Stack

- **Backend**: Python 3.11+, FastAPI, SQLite (stdlib `sqlite3`), `httpx` for any
  OpenAI-compatible LLM endpoint (OpenAI, OpenRouter, Groq, local Ollama, ...).
- **Frontend**: one HTML shell + vanilla JS/CSS, no build step, no CDN.
- **Tests/CI**: pytest, ruff, GitHub Actions on Python 3.11 / 3.12 / 3.13.

## Quickstart

```bash
git clone https://github.com/Thomas-afk01/studypilot.git
cd studypilot
uv sync --extra dev
uv run studypilot --seed-demo
# open http://127.0.0.1:8000
```

Optional AI provider (any OpenAI-compatible endpoint):

```bash
export STUDY_PILOT_BASE_URL="https://api.openai.com/v1"   # or http://localhost:11434/v1 for Ollama
export STUDY_PILOT_MODEL="gpt-4o-mini"                    # or llama3.1 for Ollama
export STUDY_PILOT_API_KEY="sk-..."                       # not needed for Ollama
```

Without a provider StudyPilot runs in offline mode: deterministic plan parsing, template
lessons, BM25-grounded tutor answers citing your sources, progress and reviews. Quiz
generation requires an AI provider.

## Features

- **Path from a plan or a goal** — paste a Markdown study plan (modules/lessons parsed
  deterministically) or type a goal and let the AI draft a structured plan.
- **Guided lesson flow** — one clear next step, lesson content with objectives, examples,
  exercises and self-check.
- **NotebookLM-style notebook** — upload or paste your sources; answers cite
  `[fonte: <title> § <heading>]` from chunks retrieved with BM25.
- **AI tutor chat** — per-lesson conversation with history, citations and a deterministic
  offline fallback.
- **Quizzes with feedback** and **SM-2-lite spaced reviews**.
- **Dashboard** — progress, streak, 14-day activity, quiz average, due reviews.

## Documentation

- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — API contract, schema, algorithms.
- [`docs/PRIOR-ART.md`](docs/PRIOR-ART.md) — NotebookLM and open-source inspiration.

## License

MIT
