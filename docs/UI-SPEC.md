# StudyPilot — frontend spec

The frontend is a single HTML shell (`src/studypilot/web/templates/index.html`), one
stylesheet and one script (`src/studypilot/web/static/style.css`, `app.js`). No build step,
no framework, no CDN, no external fonts. It talks only to the JSON API in
`docs/ARCHITECTURE.md` (§7) and uses hash routing.

The UI language is **Italian**. Copy should be short, calm and concrete.

## 1. Visual language

- **Mood**: a quiet study desk. Warm paper background, ink text, one confident accent.
- **Light tokens** (CSS variables on `:root`):
  - `--bg: #f6f4ef`, `--surface: #ffffff`, `--surface-2: #f0ede6`, `--border: #e3ded3`
  - `--text: #1f2328`, `--muted: #6b7280`
  - `--accent: #4f46e5`, `--accent-soft: #eef2ff`, `--accent-text: #ffffff`
  - `--ok: #15803d`, `--ok-soft: #e8f5ee`, `--warn: #b45309`, `--warn-soft: #fdf1df`,
    `--danger: #b91c1c`, `--danger-soft: #fdecec`
  - `--radius: 14px`, `--radius-sm: 9px`, shadows subtle (`0 1px 2px rgba(16,24,40,.05)`,
    `0 8px 24px rgba(16,24,40,.07)` on hover/nav).
- **Dark tokens** via `[data-theme="dark"]` (toggle button in sidebar, persisted in
  `localStorage.studypilot_theme`, falling back to `prefers-color-scheme`):
  `--bg:#0f1115`, `--surface:#171a21`, `--surface-2:#1f2430`, `--border:#2a3040`,
  `--text:#e7e9ee`, `--muted:#9aa3b2`, `--accent:#818cf8`, `--accent-soft:#1e2136`,
  `--accent-text:#0f1115`, `--ok:#4ade80`, `--ok-soft:#13261c`, `--warn:#fbbf24`,
  `--warn-soft:#2a2110`, `--danger:#f87171`, `--danger-soft:#2b1515`.
- **Type**: system stack `ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto,
  sans-serif`; headings weight 650–700, tight tracking; body 15–16px, line-height 1.6;
  code `ui-monospace, SFMono-Regular, Menlo, Consolas, monospace` 13.5px.
- **Layout**: desktop sidebar 236px fixed left (logo, nav, current path selector, theme
  toggle, AI status pill) + main column max-width 1040px with 28–36px padding. Under 900px
  the sidebar collapses into a top bar with a hamburger drawer. Fully usable at 380px.
- Focus rings always visible (`:focus-visible` outline 2px accent, offset 2px).
  Respect `prefers-reduced-motion`. All buttons ≥ 36px tall, touch targets ≥ 40px on mobile.

## 2. Global shell (`index.html`)

- `<aside class="sidebar">`: brand "StudyPilot" (small compass/paper-plane glyph), links:
  **Percorsi** (`#/`), **Percorso** (`#/path/:id`, current path), **Notebook**
  (`#/notebook/:id`), **Dashboard** (`#/dashboard/:id`), **Impostazioni** (`#/settings`).
  Path-specific links hidden when no path is selected. Below: current path selector
  (dropdown of paths, remembers last path in `localStorage.studypilot_last_path`), an AI
  status pill (green "AI attiva · <model>" / grey "Modalità offline" from `/api/health`),
  theme toggle.
- `<main id="app">` — the router renders here. Keep scroll position per route except when a
  route changes path id.
- Toast stack bottom-right (success/error, auto-dismiss 3.5s).
- Hash router: `#/`, `#/path/{id}`, `#/lesson/{id}`, `#/notebook/{id}`, `#/dashboard/{id}`,
  `#/settings`, unknown → `#/`. Unknown ids → friendly "non trovato" state with link home.

## 3. Views

### 3.1 Home — `#/` (Percorsi)

- Header: "I tuoi percorsi" + primary button "+ Nuovo percorso".
- Grid of path cards (1 column, max 2 on wide): title (h3), goal/description (2 lines clamp),
  progress bar + "X di Y lezioni · Z%", minutes estimate, source badge
  (`Piano Markdown` / `Obiettivo (AI)` / `Obiettivo (template offline)`), created date,
  actions: **Apri** (primary-link) and **Elimina** (ghost danger, `confirm()` before
  `DELETE /api/paths/{id}`, toast).
- Empty state: friendly card explaining the two ways to start, with the same two CTAs.
- **New path panel** (modal or slide-over, Esc closes, focus trapped):
  - Tabs: **Da piano Markdown** | **Da obiettivo**.
  - Da piano Markdown: title (optional) + textarea (≥ 12 rows) with placeholder showing a
    small plan skeleton (`# Titolo`, `## Modulo`, `### Lezione`), hint that `##` are modules
    and `###` are lessons; button "Crea percorso" → `POST /api/paths {title?, plan_markdown}`.
  - Da obiettivo: goal textarea (2–3 rows, placeholder "Es. voglio imparare SQL per analisi
    operativa"), checkbox "Genera il piano con l'AI" (checked by default; disabled with hint
    when AI is not configured) → `POST /api/paths {goal, use_ai}`.
  - Loading state on the button ("Creazione…"), inline error banner with the API `detail`,
    on success navigate to `#/path/{id}` and toast "Percorso creato".

### 3.2 Path overview — `#/path/{id}`

- Breadcrumb "Percorsi / <title>". Title (h1), goal/description, badges.
- **Progress hero**: big progress bar, "X di Y lezioni completate · Z%", minutes done vs
  estimated, and the primary CTA from `GET /api/paths/{id}/next`:
  - `in_progress` / `next_todo` → "Continua: <lesson title>" → `#/lesson/{lesson.id}`
  - `review_due` → "Ripassa: <lesson title>" (amber hint "ripasso in scadenza")
  - `all_done` → "Tutto completato — ripassa le lezioni" (links to first lesson) or a quiet
    completed state.
- **Due reviews** banner (if `review_due_count > 0`): text "Hai N lezioni da ripassare" +
  list of links (from `GET /api/paths/{id}/reviews/due`).
- **Modules**: vertical list of cards. Each module header: number, title, description,
  est minutes, lessons done/total with a mini progress. Lessons as rows inside:
  status icon (○ todo, ◐ in_progress, ● done), title, objective (one line, muted), est
  minutes right; row click → `#/lesson/{id}`; hover highlight; done rows slightly muted with
  a check.
- "Aggiungi fonti al notebook" link → `#/notebook/{id}`.

### 3.3 Lesson — `#/lesson/{id}`

- Header row: back link to the path, module name · "Lezione N", title (h1), status pill,
  est minutes; right side status action: **Segna come completata** (primary; PATCH
  `{status:"done"}`) or when done **Riapri** (PATCH `{status:"todo"}`, confirm).
- On load: `GET /api/lessons/{id}`. If `content_md` is null, immediately POST
  `/api/lessons/{id}/content` and show a skeleton ("Sto preparando la lezione…").
  Small "Rigenera" ghost button (`force:true`) with confirm, hidden while loading.
- **Two columns** (desktop ≥ 1000px: content 1fr, tutor 400px; below: stacked, tutor after
  content; on lesson page the tutor is also reachable with a floating "Tutor" button on
  narrow screens):
  - **Left — lesson card**: objective callout (accent-soft background), rendered
    `content_md` (safe markdown renderer: headings, lists, bold/italic, inline code, fenced
    code, blockquotes, pipe tables, and the `<details><summary>` blocks used for answers —
    everything else is escaped), footer action bar with "Segna come completata".
  - **Right — Tutor panel** (sticky, own scroll): header "Tutor AI" + engine pill
    (`AI` accent-soft / `Offline` surface-2, tooltip explaining offline mode), message list
    (user bubbles right accent, assistant bubbles left surface with rendered markdown and
    citation chips under the text: `[fonte: <title> § <heading>]` as small pill buttons;
    clicking toggles the snippet popover), empty state with 3 suggestion chips ("Spiegami
    più semplice", "Fammi un esempio pratico", "Interrogami su questa lezione") that fill
    and send the message, textarea autosize + send button (Enter sends, Shift+Enter newline),
    typing indicator ("Il tutor sta scrivendo…"), errors inline.
  - **Quiz card** below the lesson content: title "Verifica". If `has_quiz` is false: button
    **Genera quiz** (POST `/api/lessons/{id}/quiz`); disabled with hint "Serve un provider AI
    (Impostazioni)" when offline. When posted: show questions (numbered, 4 options as radio
    cards), **Consegna** → POST `/api/quizzes/{quiz_id}/attempt {answers}` → results panel:
    score ring or big score "3 / 4 · 75%", passed banner ("Promosso — ripasso programmato
    per il <date>") or failed notice ("Rivedi la lezione e riprova — il ripasso è
    riprogrammato"), per-question feedback (correct/incorrect + explanation), buttons
    "Rifai il quiz" (local reset) and "Nuovo quiz" (`force:true`). `last_attempt` from the
    lesson detail is shown if present.
- Status change to done shows a toast "Lezione completata — ripasso programmato" and keeps
  the user on the page.

### 3.4 Notebook — `#/notebook/{id}`

- Header: "Notebook" + path title, subtitle: "Le fonti vengono indicizzate e usate dal tutor
  per rispondere con citazioni."
- **Aggiungi fonte** card: two modes via tabs — **Carica file** (file input accepting
  `.md,.txt,.markdown`, drag & drop area, 512 KB hint) or **Incolla testo** (title +
  textarea) → `POST /api/paths/{id}/sources` (multipart `file` or JSON) → refresh list,
  toast "Fonte aggiunta".
- **Sources list**: cards with title, filename, kind badge (`md`/`txt`/`paste`), chars,
  chunks count, created date, delete button (confirm → `DELETE /api/sources/{id}`).
- Empty state explaining that sources make answers grounded and citable.

### 3.5 Dashboard — `#/dashboard/{id}`

- Header: "Dashboard" + path title + link "Apri percorso".
- 4 stat cards (grid 2×2 mobile, 4 cols desktop): **Progresso** (pct, done/total,
  minutes_done/est_minutes), **Streak** (current days with flame glyph, best, dot if
  today_active), **Quiz** (attempts, avg %), **Revisioni** (due count, next_due formatted
  "domani" / date).
- **Attività ultimi 14 giorni**: heatmap of 14 rounded squares labelled with weekday initial
  and day number; intensity from 0 (surface-2) to 4 (accent); hover/focus tooltip
  "3 attività · 17 dic"; counts come from `activity`.
- **Prossimo passo** card (same CTA logic as path overview, via `/next`).
- **Attività recente**: list from `recent` (label + relative time "2 h fa"), link to lesson
  when `lesson_id` present.

### 3.6 Settings — `#/settings`

- Card **Provider AI**: fields base_url (placeholder `https://api.openai.com/v1`), model
  (placeholder `gpt-4o-mini`), api_key (password, placeholder "•••••••• (già impostata)" or
  "non impostata"; empty = keep, explicit "Rimuovi chiave" checkbox clears), status lines
  from `GET /api/settings`: configured pill, provider, effective source (`db` / `env` /
  `default`), notice if env overrides are active. Save → PUT `/api/settings`, toast, refresh
  sidebar pill.
- Short help card with two recipes: OpenAI (`https://api.openai.com/v1` + model + key) and
  Ollama locale (`http://localhost:11434/v1`, model `llama3.1`, chiave vuota), plus a
  privacy note: the key stays in the local SQLite database and is only sent to the
  configured base URL.
- Card **Modalità offline**: lists what works without AI (piano Markdown, lezioni template,
  tutor con citazioni dalle fonti, progressi e ripassi) and what needs AI (piano da
  obiettivo con AI, generazione lezioni AI, chat AI, quiz).

## 4. JavaScript architecture (vanilla, ~700–1000 lines)

- One module IIFE (or plain script with `"use strict"`); small helpers:
  `api(method, path, body)` → fetch JSON with error handling (`detail`), `h()`/`el()` DOM
  builder, `escapeHtml`, `renderMarkdown(text)`, `toast(msg, kind)`, `fmtDate`,
  `relTime`, `navigate(hash)`.
- State object: `{paths, path, lesson, health, settings, lastPath}` — no framework, no
  global leakage beyond `window.Studypilot` if useful.
- Router maps hash → async render function; each render fetches its data, shows a skeleton
  while loading, and updates `document.title` ("Percorso · StudyPilot", etc.). Abort/ignore
  stale renders when the hash changes mid-flight (simple token counter).
- All dynamic text inserted with `textContent`; only `renderMarkdown` produces HTML from
  escaped input. Never inject raw API/LLM HTML. Citations rendered as text + chips.
- Keyboard: Esc closes modal/drawer, `/` focuses chat input on lesson page; visible labels
  and `aria-*` on interactive controls; semantic headings; `lang="it"`.

## 5. Definition of done

- All six views work end-to-end against the real backend with `--seed-demo`.
- Light + dark themes look intentional; no layout breakage at 380px, 768px, 1280px.
- No console errors, no failed network calls during the happy paths.
- Screenshots saved in `docs/screenshots/` (home, path, lesson with chat + quiz, notebook,
  dashboard, settings, plus one mobile-width shot) and referenced from the README.
- No external requests (fonts, icons, CDNs) at runtime.
