"""Notebook: source ingestion, Markdown-aware chunking, tokenisation and BM25 retrieval.

Deterministic and embedding-free: chunks are tokenised (Italian + English stopwords) and
ranked with Okapi BM25 (k1=1.5, b=0.75). Retrieval is always filtered by path_id.
"""

from __future__ import annotations

import math
import re
import sqlite3
from dataclasses import dataclass, field
from pathlib import PurePath

from . import db

MAX_SOURCE_CHARS = 512 * 1024
CHUNK_TARGET = 900
CHUNK_OVERLAP = 120
MIN_CHUNK_CHARS = 20
SNIPPET_MAX_CHARS = 280

TOKEN_RE = re.compile(r"[0-9a-zàâäéèêëìîïíòôöùûüç]+")

STOPWORDS = frozenset(
    {
        # Italian articles, prepositions, conjunctions, common words
        "il", "lo", "la", "i", "gli", "le", "un", "uno", "una", "di", "del", "dello",
        "della", "dei", "degli", "delle", "da", "dal", "dallo", "dalla", "dai", "dagli",
        "dalle", "in", "nel", "nello", "nella", "nei", "negli", "nelle", "con", "per",
        "tra", "fra", "su", "sul", "sullo", "sulla", "sui", "sugli", "sulle", "a", "al",
        "allo", "alla", "ai", "agli", "alle", "e", "ed", "o", "od", "ma", "se", "non",
        "che", "chi", "cui", "cosa", "come", "quando", "dove", "perché", "più", "anche",
        "sono", "è", "essere", "avere", "ha", "hanno", "ho", "hai", "sia", "questo",
        "questa", "questi", "queste", "quello", "quella", "quelli", "quelle", "suo",
        "sua", "loro", "ogni", "molto", "poco", "già", "ancora", "poi", "quindi", "cioè",
        "infatti", "ne", "ci", "si", "mi", "ti", "vi", "sì", "no", "deve", "può", "fare",
        "viene", "vengono", "de",
        # English articles, prepositions, conjunctions, common words
        "the", "and", "for", "with", "that", "this", "these", "those", "from", "into",
        "about", "over", "under", "are", "was", "were", "will", "would", "can", "could",
        "should", "have", "has", "had", "not", "but", "or", "if", "then", "than", "as",
        "at", "by", "on", "of", "to", "is", "it", "its", "be", "been", "being", "an",
        "we", "you", "they", "he", "she", "his", "her", "their", "our", "your", "my",
        "me", "him", "them", "us", "do", "does", "did", "so", "such",
    }
)


class NotebookError(ValueError):
    """Validation error for source ingestion (maps to HTTP 422)."""


def normalise_text(text: str) -> str:
    """Normalise newlines, enforce the 512 KB cap and reject empty content."""
    if not isinstance(text, str):
        raise NotebookError("Source content must be text")
    normalised = text.replace("\r\n", "\n").replace("\r", "\n")
    if len(normalised) > MAX_SOURCE_CHARS:
        normalised = normalised[:MAX_SOURCE_CHARS]
    if not normalised.strip():
        raise NotebookError("Source content is empty")
    return normalised


def kind_from_filename(filename: str | None) -> str:
    """Map a file extension to a source kind: md, txt or paste."""
    if not filename:
        return "paste"
    suffix = PurePath(filename).suffix.lower()
    if suffix in (".md", ".markdown"):
        return "md"
    if suffix == ".txt":
        return "txt"
    return "txt"


@dataclass
class ChunkData:
    position: int
    heading: str
    text: str


@dataclass
class RetrievedChunk:
    source_id: int
    title: str
    heading: str
    text: str
    score: float
    snippet: str = ""
    position: int = 0
    chunk_id: int | None = None


def tokenize(text: str) -> list[str]:
    """Lowercase, regex tokenise and remove Italian/English stopwords."""
    return [token for token in TOKEN_RE.findall((text or "").lower()) if token not in STOPWORDS]


_HEADING_RE = re.compile(r"^(#{1,4})\s+(.*)$")


def _split_long_section(text: str) -> list[str]:
    """Split a long section into ~900-char chunks with ~120-char overlap."""
    text = text.strip()
    if len(text) <= CHUNK_TARGET:
        return [text] if text else []
    chunks: list[str] = []
    start = 0
    length = len(text)
    while start < length:
        end = min(start + CHUNK_TARGET, length)
        if end < length:
            window_start = start + CHUNK_TARGET // 2
            boundary = -1
            for match in re.finditer(r"[.!?](?:\s)|\n", text[window_start:end]):
                boundary = window_start + match.end()
            if boundary > window_start:
                end = boundary
            else:
                space = text.rfind(" ", window_start, end)
                if space > window_start:
                    end = space + 1
        chunk = text[start:end].strip()
        if len(chunk) >= MIN_CHUNK_CHARS:
            chunks.append(chunk)
        if end >= length:
            break
        next_start = end - CHUNK_OVERLAP
        if next_start <= start:
            next_start = end
        else:
            # Snap forward to the next word boundary so overlap does not cut words.
            space = text.find(" ", next_start, end)
            if space != -1:
                next_start = space + 1
        start = next_start
    return chunks


def _norm_title(value: str | None) -> str:
    """Normalise a title for comparison (strip markdown emphasis, collapse spaces)."""
    if not value:
        return ""
    cleaned = value.replace("**", "").replace("__", "").replace("`", "")
    return " ".join(cleaned.split()).casefold()


def chunk_markdown(text: str, title: str | None = None) -> list[ChunkData]:
    """Split Markdown on headings (#..####), keeping a heading path per chunk.

    When ``title`` matches the document's leading ``#`` heading, that heading is left out
    of the heading path so citations do not repeat the source title.
    """
    normalised = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = normalised.split("\n")
    # heading path entries: (level, title)
    stack: list[tuple[int, str]] = []
    sections: list[tuple[str, list[str]]] = []
    current_heading = "Introduzione"
    current_lines: list[str] = []
    in_fence = False
    normalised_title = _norm_title(title)
    for line in lines:
        stripped = line.lstrip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            current_lines.append(line)
            continue
        if not in_fence:
            match = _HEADING_RE.match(line)
            if match:
                if current_lines:
                    sections.append((current_heading, current_lines))
                level = len(match.group(1))
                heading_title = match.group(2).strip()
                while stack and stack[-1][0] >= level:
                    stack.pop()
                stack.append((level, heading_title))
                parts = [item[1] for item in stack]
                if (
                    normalised_title
                    and stack
                    and stack[0][0] == 1
                    and _norm_title(stack[0][1]) == normalised_title
                ):
                    parts = parts[1:]
                current_heading = " / ".join(parts) if parts else "Introduzione"
                current_lines = []
                continue
        current_lines.append(line)
    if current_lines:
        sections.append((current_heading, current_lines))

    chunks: list[ChunkData] = []
    position = 0
    for heading, section_lines in sections:
        body = "\n".join(section_lines).strip()
        if not body:
            continue
        for piece in _split_long_section(body):
            if len(piece.strip()) < MIN_CHUNK_CHARS:
                continue
            chunks.append(ChunkData(position=position, heading=heading, text=piece.strip()))
            position += 1
    return chunks


def make_snippet(text: str, query_tokens: list[str], max_chars: int = SNIPPET_MAX_CHARS) -> str:
    """Return a <= 280-char window around the first matching token."""
    if not text:
        return ""
    tokens = tokenize(text)
    query_set = set(query_tokens)
    match_index = next((i for i, token in enumerate(tokens) if token in query_set), None)
    if match_index is None:
        snippet = text.strip()
        return snippet if len(snippet) <= max_chars else snippet[:max_chars].rstrip() + "…"
    # Locate the character offset of the match_index-th token in the original text.
    lowered = text.lower()
    offset = 0
    char_pos = 0
    for found_index, match in enumerate(TOKEN_RE.finditer(lowered)):
        token = match.group(0)
        if token in STOPWORDS:
            continue
        if found_index >= 0 and offset == match_index:
            char_pos = match.start()
            break
        offset += 1
    else:
        char_pos = 0
    start = max(0, char_pos - 80)
    end = min(len(text), start + max_chars)
    if end - start < max_chars:
        start = max(0, end - max_chars)
    snippet = text[start:end].strip()
    if start > 0:
        snippet = "…" + snippet
    if end < len(text):
        snippet = snippet + "…"
    if len(snippet) > max_chars:
        snippet = snippet[: max_chars - 1].rstrip() + "…"
    return snippet


@dataclass
class BM25Index:
    """Okapi BM25 index (k1=1.5, b=0.75) over chunk heading + text."""

    chunks: list[dict] = field(default_factory=list)
    k1: float = 1.5
    b: float = 0.75
    _tokens: list[list[str]] = field(default_factory=list, init=False, repr=False)
    _doc_freq: dict[str, int] = field(default_factory=dict, init=False, repr=False)
    _avgdl: float = field(default=0.0, init=False, repr=False)

    def __post_init__(self) -> None:
        self._tokens = []
        self._doc_freq = {}
        total_length = 0
        for chunk in self.chunks:
            tokens = tokenize(f"{chunk.get('heading') or ''} {chunk.get('text') or ''}")
            self._tokens.append(tokens)
            total_length += len(tokens)
            for token in set(tokens):
                self._doc_freq[token] = self._doc_freq.get(token, 0) + 1
        self._avgdl = (total_length / len(self.chunks)) if self.chunks else 0.0

    def _idf(self, token: str) -> float:
        n_docs = len(self.chunks)
        df = self._doc_freq.get(token, 0)
        if df == 0 or n_docs == 0:
            return 0.0
        return math.log(1.0 + (n_docs - df + 0.5) / (df + 0.5))

    def _score(self, doc_index: int, query_tokens: list[str]) -> float:
        tokens = self._tokens[doc_index]
        if not tokens or not query_tokens:
            return 0.0
        length = len(tokens)
        counts: dict[str, int] = {}
        for token in tokens:
            counts[token] = counts.get(token, 0) + 1
        avgdl = self._avgdl or 1.0
        score = 0.0
        for token in query_tokens:
            tf = counts.get(token, 0)
            if tf == 0:
                continue
            idf = self._idf(token)
            denom = tf + self.k1 * (1.0 - self.b + self.b * length / avgdl)
            score += idf * (tf * (self.k1 + 1.0)) / denom
        return score

    def search(self, query: str, k: int = 4) -> list[RetrievedChunk]:
        query_tokens = tokenize(query)
        if not query_tokens or not self.chunks:
            return []
        scored: list[tuple[float, int]] = []
        for index in range(len(self.chunks)):
            score = self._score(index, query_tokens)
            if score > 0:
                scored.append((score, index))
        scored.sort(
            key=lambda item: (
                -item[0],
                int(self.chunks[item[1]].get("position") or 0),
                int(self.chunks[item[1]].get("id") or 0),
                int(self.chunks[item[1]].get("source_id") or 0),
            )
        )
        results: list[RetrievedChunk] = []
        for score, index in scored[:k]:
            chunk = self.chunks[index]
            text = chunk.get("text") or ""
            results.append(
                RetrievedChunk(
                    source_id=int(chunk.get("source_id") or 0),
                    title=chunk.get("title") or "",
                    heading=chunk.get("heading") or "",
                    text=text,
                    score=score,
                    snippet=make_snippet(text, query_tokens),
                    position=int(chunk.get("position") or 0),
                    chunk_id=chunk.get("id"),
                )
            )
        return results


def retrieve(conn: sqlite3.Connection, path_id: int, query: str, k: int = 4) -> list[RetrievedChunk]:
    """Retrieve top-k chunks for a path (always filtered by path_id)."""
    rows = conn.execute(
        "SELECT c.id, c.source_id, c.path_id, c.position, c.heading, c.text, s.title "
        "FROM chunks c JOIN sources s ON s.id = c.source_id "
        "WHERE c.path_id = ? ORDER BY c.position, c.id",
        (path_id,),
    ).fetchall()
    chunks = [dict(row) for row in rows]
    if not chunks:
        return []
    return BM25Index(chunks).search(query, k=k)


def add_source(
    conn: sqlite3.Connection,
    path_id: int,
    *,
    title: str,
    content: str,
    kind: str = "paste",
    filename: str | None = None,
    created_at: str | None = None,
) -> int:
    """Insert a source, chunk it and store chunks; return the source id."""
    normalised = normalise_text(content)
    if kind not in ("md", "txt", "paste"):
        kind = "txt"
    title = (title or "").strip() or (filename or "Appunti")
    created_at = created_at or db.utcnow()
    cur = conn.execute(
        "INSERT INTO sources (path_id, title, filename, kind, content, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (path_id, title, filename, kind, normalised, created_at),
    )
    source_id = int(cur.lastrowid)
    chunks = chunk_markdown(normalised, title=title)
    for chunk in chunks:
        conn.execute(
            "INSERT INTO chunks (source_id, path_id, position, heading, text) VALUES (?, ?, ?, ?, ?)",
            (source_id, path_id, chunk.position, chunk.heading, chunk.text),
        )
    conn.commit()
    return source_id


def source_summary(conn: sqlite3.Connection, source_id: int) -> dict | None:
    row = conn.execute(
        "SELECT s.id, s.title, s.filename, s.kind, s.created_at, LENGTH(s.content) AS chars, "
        "(SELECT COUNT(*) FROM chunks c WHERE c.source_id = s.id) AS chunks "
        "FROM sources s WHERE s.id = ?",
        (source_id,),
    ).fetchone()
    return dict(row) if row is not None else None


def list_sources(conn: sqlite3.Connection, path_id: int) -> list[dict]:
    rows = conn.execute(
        "SELECT s.id, s.title, s.filename, s.kind, s.created_at, LENGTH(s.content) AS chars, "
        "(SELECT COUNT(*) FROM chunks c WHERE c.source_id = s.id) AS chunks "
        "FROM sources s WHERE s.path_id = ? ORDER BY s.id",
        (path_id,),
    ).fetchall()
    return [dict(row) for row in rows]


def delete_source(conn: sqlite3.Connection, source_id: int) -> bool:
    cur = conn.execute("DELETE FROM sources WHERE id = ?", (source_id,))
    conn.commit()
    return cur.rowcount > 0
