# Prior art — what already exists and what StudyPilot borrows

Research date: 17 December 2026. StudyPilot is not trying to reinvent NotebookLM; it takes
the patterns that make these tools useful for a single self-learner and keeps the code
small enough to read in an afternoon.

| Tool | What it is good at | What StudyPilot borrows |
|---|---|---|
| **Google NotebookLM** (notebooklm.google.com) | Source-grounded answers with inline citations, "Studio" artifacts (notes, quizzes, flashcards, audio overviews, reports), notebooks built from your own documents | Grounding answers on user sources with visible citations; per-source quiz generation; the idea that the learner's own material is the best context |
| **Open Notebook** (open-source, local-first NotebookLM alternative) | Self-hosted notebooks, multi-provider LLM support including local Ollama, privacy-first | Local-first SQLite storage; provider-agnostic AI configuration (OpenAI-compatible base URL + model + key); no account required |
| **Aula** (open-source AI tutor) | Turns lectures/slides into a course, interactive study | "Course from raw material" framing: raw notes → ordered lessons |
| **OpenTutor / StudyCoach** (open-source, self-hosted study workspaces) | Upload material → notes, quizzes, flashcards, adaptive tutor, spaced repetition, focus timer, 7 question types | Spaced-repetition reviews tied to completed lessons; quiz + feedback loop; single lean dashboard |
| **AI study planners** (e.g. `arshpreetw11/studypilot`, `hk202202/ai-study-planner`, `Merolearns/study-planner`, `hym55gzkhj-alt/study-planner`) | Syllabus → adaptive plan, spaced-repetition calendar, AI-generated quizzes, Google/Apple calendar export | The core loop: goal/syllabus → ordered plan → one next step → progress |
| **Anki / SuperMemo (SM-2)** | Proven SM-2 scheduling for long-term retention | Simplified SM-2-lite intervals on lesson reviews |

## What is different here

1. **Plan-first, not document-first.** Most NotebookLM-style tools start from documents and
   answer questions. StudyPilot starts from a *plan* (a Markdown study plan or a one-line
   goal), turns it into modules and lessons, and then keeps the learner moving one lesson at
   a time — the notebook is a supporting asset, not the product.
2. **Works without an AI provider.** Deterministic Markdown plan parsing, template lessons,
   a BM25 retrieval tutor and progress/SRS tracking all work offline; AI is an enhancement
   with explicit fallbacks, not a hard dependency.
3. **One tiny dependency set.** FastAPI + SQLite + a single HTML/JS shell, no build step,
   no vector database, no account, no CDN; the whole app is a handful of readable Python
   modules and one SQLite file.
4. **Italian-first for a concrete case.** The bundled example plan is a realistic 14-day
   study plan (operations & payroll automation) with Italian sources, so the demo doubles
   as a working setup rather than a toy dataset.

## Not built (deliberately, for now)

Audio overviews / TTS, PDF and web scraping sources, full Anki-compatible export,
multi-user accounts, embeddings-based retrieval, calendar sync. All are listed in the
roadmap; each one should earn its complexity.
