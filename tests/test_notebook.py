"""Tests for notebook ingestion, chunking, tokenisation and BM25 retrieval."""

from __future__ import annotations

import pytest

from studypilot import db, notebook, planner


def test_normalise_text_newlines_and_cap():
    assert notebook.normalise_text("a\r\nb\rc") == "a\nb\nc"
    big = "a" * (notebook.MAX_SOURCE_CHARS + 100)
    assert len(notebook.normalise_text(big)) == notebook.MAX_SOURCE_CHARS


def test_normalise_text_rejects_empty_and_non_string():
    with pytest.raises(notebook.NotebookError):
        notebook.normalise_text("   \n\t ")
    with pytest.raises(notebook.NotebookError):
        notebook.normalise_text(None)  # type: ignore[arg-type]


def test_kind_from_filename():
    assert notebook.kind_from_filename("note.md") == "md"
    assert notebook.kind_from_filename("NOTE.MARKDOWN") == "md"
    assert notebook.kind_from_filename("appunti.txt") == "txt"
    assert notebook.kind_from_filename("file.unknown") == "txt"
    assert notebook.kind_from_filename(None) == "paste"


def test_chunk_markdown_heading_paths_and_positions():
    markdown = (
        "Preamble text long enough to be a chunk.\n\n"
        "# Capitolo 1\n\nTesto del capitolo uno abbastanza lungo.\n\n"
        "## Sezione A\n\nContenuto della sezione A con abbastanza parole.\n\n"
        "### Dettaglio\n\nContenuto del dettaglio con abbastanza parole.\n\n"
        "# Capitolo 2\n\nTesto del capitolo due abbastanza lungo.\n"
    )
    chunks = notebook.chunk_markdown(markdown)
    headings = [chunk.heading for chunk in chunks]
    assert headings == [
        "Introduzione",
        "Capitolo 1",
        "Capitolo 1 / Sezione A",
        "Capitolo 1 / Sezione A / Dettaglio",
        "Capitolo 2",
    ]
    assert [chunk.position for chunk in chunks] == [0, 1, 2, 3, 4]
    assert "Testo del capitolo uno" in chunks[1].text


def test_chunk_markdown_ignores_headings_inside_fences():
    markdown = (
        "# Vero\n\n"
        "```markdown\n## Finto\n### Finto\n```\n\n"
        "Testo dopo il blocco di codice abbastanza lungo.\n"
    )
    chunks = notebook.chunk_markdown(markdown)
    assert len(chunks) == 1
    assert chunks[0].heading == "Vero"
    assert "## Finto" in chunks[0].text


def test_chunk_markdown_drops_short_chunks_and_empty_sections():
    markdown = "# Titolo\n\ncorto\n\n## Seconda\n\n## Terza\n\nContenuto abbastanza lungo per superare il minimo.\n"
    chunks = notebook.chunk_markdown(markdown)
    assert len(chunks) == 1
    assert chunks[0].heading == "Titolo / Terza"


def test_chunk_markdown_leaves_out_title_matching_first_heading():
    markdown = (
        "# Glossario payroll\n\n"
        "## Cedolino\n\nContenuto abbastanza lungo per diventare un chunk.\n\n"
        "## Contributi\n\nAltro contenuto abbastanza lungo per un chunk.\n"
    )
    chunks = notebook.chunk_markdown(markdown, title="Glossario payroll")
    assert [chunk.heading for chunk in chunks] == ["Cedolino", "Contributi"]
    chunks_without_title = notebook.chunk_markdown(markdown)
    assert chunks_without_title[0].heading == "Glossario payroll / Cedolino"
    other_title = notebook.chunk_markdown(markdown, title="Un altro titolo")
    assert other_title[0].heading == "Glossario payroll / Cedolino"


def test_add_source_headings_do_not_repeat_the_source_title(conn, sample_path):
    source_id = notebook.add_source(
        conn,
        sample_path["path_id"],
        title="Glossario payroll",
        content=(
            "# Glossario payroll\n\n"
            "## Cedolino\n\nContenuto abbastanza lungo per diventare un chunk.\n"
        ),
        kind="md",
    )
    rows = conn.execute(
        "SELECT heading FROM chunks WHERE source_id = ? ORDER BY position", (source_id,)
    ).fetchall()
    assert [row["heading"] for row in rows] == ["Cedolino"]


def test_chunk_long_section_splits_with_overlap_and_size_limit():
    sentence = "Questa è una frase di prova che parla di query e ticket. "
    text = "# Lunga\n\n" + sentence * 50
    chunks = notebook.chunk_markdown(text)
    assert len(chunks) > 1
    assert all(len(chunk.text) <= notebook.CHUNK_TARGET for chunk in chunks)
    for previous, current in zip(chunks, chunks[1:], strict=False):
        prev_words = set(previous.text.split()[-10:])
        cur_words = set(current.text.split()[:20])
        assert prev_words & cur_words
    assert [chunk.position for chunk in chunks] == list(range(len(chunks)))


def test_tokenize_lowercases_keeps_accents_and_drops_stopwords():
    tokens = notebook.tokenize("Il Caffè è PERCHÉ per the AND Ticket, SQL 2026!")
    assert "caffè" in tokens
    assert "ticket" in tokens
    assert "sql" in tokens
    assert "2026" in tokens
    assert "il" not in tokens
    assert "perché" not in tokens
    assert "the" not in tokens
    assert "and" not in tokens


def _chunks():
    return [
        {
            "id": 1,
            "source_id": 1,
            "position": 0,
            "heading": "Introduzione",
            "text": "Questo documento parla di giardinaggio e fiori.",
            "title": "Doc",
        },
        {
            "id": 2,
            "source_id": 1,
            "position": 1,
            "heading": "SQL / JOIN",
            "text": "JOIN collega ticket e dipendenti con una query SQL.",
            "title": "Doc",
        },
        {
            "id": 3,
            "source_id": 2,
            "position": 2,
            "heading": "Query",
            "text": "La query sui ticket aperti usa GROUP BY e HAVING.",
            "title": "Doc",
        },
    ]


def test_bm25_ranks_relevant_chunk_first():
    index = notebook.BM25Index(_chunks())
    results = index.search("query ticket aperti", k=3)
    assert results
    assert results[0].source_id == 2
    assert results[0].heading == "Query"
    assert all(result.score > 0 for result in results)
    assert len(results) <= 3


def test_bm25_returns_empty_for_no_match_or_empty_query():
    index = notebook.BM25Index(_chunks())
    assert index.search("astronauta") == []
    assert index.search("") == []
    assert notebook.BM25Index([]).search("query") == []


def test_bm25_tie_break_by_position_and_k_limit():
    chunks = [
        {"id": 1, "source_id": 1, "position": 5, "heading": "", "text": "alpha beta gamma", "title": "A"},
        {"id": 2, "source_id": 1, "position": 2, "heading": "", "text": "alpha beta gamma", "title": "B"},
        {"id": 3, "source_id": 1, "position": 9, "heading": "", "text": "alpha beta gamma", "title": "C"},
    ]
    results = notebook.BM25Index(chunks).search("alpha", k=2)
    assert [result.position for result in results] == [2, 5]
    assert results[0].score == pytest.approx(results[1].score)


def test_bm25_heading_contributes_to_matching():
    chunks = [
        {"id": 1, "source_id": 1, "position": 0, "heading": "Cedolino", "text": "testo generico", "title": "T"},
        {"id": 2, "source_id": 1, "position": 1, "heading": "Altro", "text": "testo generico", "title": "T"},
    ]
    results = notebook.BM25Index(chunks).search("cedolino")
    assert len(results) == 1
    assert results[0].heading == "Cedolino"


def test_snippet_is_short_and_centered_on_match():
    text = "premessa " * 40 + "la query sui ticket è importante " + "finale " * 40
    snippet = notebook.make_snippet(text, notebook.tokenize("query ticket"))
    assert len(snippet) <= notebook.SNIPPET_MAX_CHARS
    assert "query" in snippet
    assert snippet.startswith("…")
    assert snippet.endswith("…")


def test_snippet_without_match_is_capped():
    snippet = notebook.make_snippet("parola " * 200, notebook.tokenize("inesistente"))
    assert len(snippet) <= notebook.SNIPPET_MAX_CHARS


def test_add_list_summary_delete_source_and_chunks(conn, sample_path):
    path_id = sample_path["path_id"]
    source_id = notebook.add_source(
        conn,
        path_id,
        title="Appunti SQL",
        content="# SQL\n\n## Query\n\n" + "SELECT e FROM tickets WHERE status = 'open'. " * 20,
        kind="md",
        filename="sql.md",
        created_at="2026-12-18T09:00:00+00:00",
    )
    summary = notebook.source_summary(conn, source_id)
    assert summary is not None
    assert summary["title"] == "Appunti SQL"
    assert summary["filename"] == "sql.md"
    assert summary["kind"] == "md"
    assert summary["chars"] > 0
    assert summary["chunks"] >= 1
    listed = notebook.list_sources(conn, path_id)
    assert len(listed) == 1
    assert listed[0]["id"] == source_id
    result = notebook.retrieve(conn, path_id, "query ticket select", k=4)
    assert result
    assert all(chunk.source_id == source_id for chunk in result)
    assert notebook.delete_source(conn, source_id) is True
    assert notebook.source_summary(conn, source_id) is None
    remaining = conn.execute("SELECT COUNT(*) FROM chunks WHERE source_id = ?", (source_id,)).fetchone()[0]
    assert remaining == 0
    assert notebook.delete_source(conn, source_id) is False


def test_retrieve_filters_by_path_id(conn, sample_path):
    other_draft = planner.PlanDraft(title="Altro", description="", modules=[])

    other_path_id = db.insert_plan_draft(conn, other_draft, source_type="plan_md", goal=None)
    notebook.add_source(conn, sample_path["path_id"], title="A", content="# A\n\nquery ticket importante qui nel testo", kind="md")
    notebook.add_source(conn, other_path_id, title="B", content="# B\n\nquery ticket importante qui nel testo", kind="md")
    results = notebook.retrieve(conn, other_path_id, "query ticket")
    assert results
    assert all(chunk.title == "B" for chunk in results)
    assert notebook.retrieve(conn, other_path_id, "inesistente") == []


def test_retrieve_empty_without_sources(conn, sample_path):
    assert notebook.retrieve(conn, sample_path["path_id"], "qualsiasi cosa") == []
