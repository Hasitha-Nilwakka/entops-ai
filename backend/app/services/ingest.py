"""Idempotent document ingestion pipeline (`documents` -> `document_chunks`).

Connects our Milestone 2.1 building blocks end-to-end:
1. Queries seeded `Documents` metadata rows from PostgreSQL.
2. Reads each raw UTF-8 Markdown file from `<repo_root>/<document.source_path>`.
3. Slices Markdown into context-prepended `ChunkDraft` items (`chunking.py`).
4. Batch-embeds chunk texts into 768-dim unit vectors (`embeddings.py`).
5. Atomically replaces `DocumentChunks` per document with `Vector(768)` + `TSVECTOR`.
"""

from dataclasses import dataclass, field
from pathlib import Path
from uuid import uuid4

from sqlalchemy import delete, func, insert, select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.document import DocumentChunks, Documents
from app.services.chunking import chunk_markdown
from app.services.embeddings import embed_texts

# ---------------------------------------------------------------------------
# Stage 1: Repository Path Anchor & Typed Ingestion Summary
# ---------------------------------------------------------------------------

# Anchor paths to `__file__` instead of `Path.cwd()` so running from `backend/`
# (`cd backend && uv run python -m app.services.ingest`) resolves `<repo_root>/data/...`
# reliably: parents[0]=services, [1]=app, [2]=backend, [3]=repo root.
REPO_ROOT = Path(__file__).resolve().parents[3]


@dataclass(slots=True)
class IngestSummary:
    """Structured summary returned by `run_ingest()` for CLI output and pytest checks.

    Why `field(default_factory=dict)` instead of `= {}`?
    - In Python, a mutable default like `{}` would be shared across every instance in
      memory! `default_factory=dict` creates a fresh dictionary per `IngestSummary()`.
    """

    documents_processed: int = 0
    total_chunks: int = 0
    chunks_per_document: dict[str, int] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Stage 2: Safe UTF-8 Markdown File Loader
# ---------------------------------------------------------------------------


def _read_document_markdown(source_path: str) -> str:
    """Resolves `source_path` against `REPO_ROOT` and reads UTF-8 Markdown text."""
    candidate = Path(source_path)
    file_path = candidate if candidate.is_absolute() else REPO_ROOT / candidate

    if not file_path.is_file():
        raise FileNotFoundError(f"Document markdown file not found at: {file_path}")

    # Always pass `encoding="utf-8"` explicitly so Nordic characters (Göteborg, Søren,
    # København) and em-dashes never fail on non-UTF-8 system locales.
    return file_path.read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# Stage 3: Per-Document Atomic Upsert (`DELETE` + Bulk `INSERT`)
# ---------------------------------------------------------------------------


def ingest_document(session: Session, document: Documents) -> int:
    """Chunks, embeds, and atomically replaces all `DocumentChunks` for one document.

    Architectural order of operations:
    - Phase A (File I/O + CPU + Cloud API) runs *before* touching PostgreSQL. If a file
      is missing or a cloud API call fails, zero DB locks were held and the existing
      committed chunks in `document_chunks` remain 100% untouched!
    - Phase B/C deletes prior chunks for `document.id` and bulk-inserts fresh chunks
      inside one fast transaction. Deleting first prevents leftover "zombie chunks"
      when an edited document shrinks (e.g., from 16 chunks down to 14).
    """
    # Phase A: Read, chunk, and batch-embed in memory first.
    markdown_text = _read_document_markdown(document.source_path)
    drafts = chunk_markdown(markdown_text, document.title)
    vectors = embed_texts(
        [draft.content for draft in drafts],
        task_type="RETRIEVAL_DOCUMENT",
    )

    if len(vectors) != len(drafts):
        raise RuntimeError(
            f"Embedding count mismatch for {document.source_path}: "
            f"expected {len(drafts)}, got {len(vectors)}."
        )

    # Phase B: Build row dicts for a single multi-row SQL INSERT statement.
    # Note: `func.to_tsvector("english", ...)` asks PostgreSQL to stem English words
    # and record word positions directly inside SQL for fast GIN full-text search.
    rows = [
        {
            "id": uuid4(),
            "document_id": document.id,
            "chunk_index": draft.chunk_index,
            "page_number": draft.page_number,
            "content": draft.content,
            "embedding": vector,
            "content_tsv": func.to_tsvector("english", draft.content),
            "tokens_count": draft.tokens_count,
        }
        for draft, vector in zip(drafts, vectors, strict=True)
    ]

    # Phase C: Atomic swap inside one transaction (`commit` all or `rollback` all).
    # Important SQLAlchemy 2.0 detail: we use `insert(DocumentChunks).values(rows)`
    # rather than `session.execute(insert(DocumentChunks), rows)` because `rows`
    # contains a SQL expression (`func.to_tsvector`), which must be compiled into SQL!
    try:
        session.execute(
            delete(DocumentChunks).where(DocumentChunks.document_id == document.id)
        )
        if rows:
            session.execute(insert(DocumentChunks).values(rows))
        session.commit()
    except Exception:
        session.rollback()
        raise

    return len(rows)


# ---------------------------------------------------------------------------
# Stage 4: Full Corpus Orchestrator (`run_ingest`)
# ---------------------------------------------------------------------------


def _ingest_all_with_session(session: Session) -> IngestSummary:
    """Loads all seeded `Documents` in deterministic order and ingests each one."""
    documents = list(
        session.scalars(select(Documents).order_by(Documents.source_path)).all()
    )
    if not documents:
        print(
            "No documents found in `documents` table. "
            "Run `uv run python -m app.db.seed` first."
        )
        return IngestSummary()

    summary = IngestSummary()
    for doc in documents:
        chunk_count = ingest_document(session, doc)
        summary.documents_processed += 1
        summary.total_chunks += chunk_count
        summary.chunks_per_document[doc.title] = chunk_count
        print(f"  [OK] {doc.source_path} -> {chunk_count} chunks")

    print(
        f"Ingestion complete: {summary.documents_processed} documents, "
        f"{summary.total_chunks} total chunks."
    )
    return summary


def run_ingest(session: Session | None = None) -> IngestSummary:
    """Entry function supporting both standalone CLI runs and injected test sessions."""
    if session is not None:
        return _ingest_all_with_session(session)

    with SessionLocal() as db:
        return _ingest_all_with_session(db)


# ---------------------------------------------------------------------------
# Stage 5: CLI Entry Point (`uv run python -m app.services.ingest`)
# ---------------------------------------------------------------------------

# `__name__ == "__main__"` is True ONLY when executed directly from the terminal,
# preventing accidental database ingestion when tests import helpers from this file.
if __name__ == "__main__":
    run_ingest()
