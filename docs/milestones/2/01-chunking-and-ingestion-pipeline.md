# 2.1 Chunking, Embeddings & Idempotent Ingestion Pipeline

**Objective:** Split all 5 NordicWorks markdown documents into clean, citation-ready chunks, compute 768-dimensional embeddings and Postgres `tsvector` values, and load them idempotently into `document_chunks`.

## Steps

1. **Add embedding & tokenizer dependencies** in `backend/pyproject.toml`:
   - `google-genai` (official Google GenAI SDK supporting both Gemini API and Vertex AI).
   - `tiktoken` (optional, or simple word/token estimator for `tokens_count`).
   - Run `cd backend && uv sync`.

2. **Create a markdown-aware chunker** in `backend/app/services/chunking.py`:
   - Split markdown by `## ` / `### ` headings first so tables and policy rules stay together.
   - If a section exceeds ~450 tokens (~1,800 chars), split further on paragraph breaks with ~60-token overlap.
   - Prepend the document title + section heading to each chunk so isolated chunks retain context.
   - Return a typed list of `ChunkDraft(chunk_index, page_number, section_title, content, tokens_count)`.

3. **Create an embedding provider** in `backend/app/services/embeddings.py`:
   - Expose a clean interface `embed_texts(texts: list[str], task_type: str = "RETRIEVAL_DOCUMENT") -> list[list[float]]` and `embed_query(text: str) -> list[float]` returning **768-dim** vectors (`output_dimensionality=768` matching `Vector(768)` in `document_chunks`).
   - Support two modes via `.env` (`EMBEDDING_PROVIDER=gemini` or `local`):
     - `gemini` / `vertex`: uses `google-genai` (`gemini-embedding-001` or `text-embedding-004` with `output_dimensionality=768`).
     - `local`: lightweight deterministic hashed/sentence embedding fallback so offline tests and CI never fail when cloud credentials aren't set.

4. **Create the idempotent ingestion CLI** in `backend/app/services/ingest.py`:
   - Load all rows from `documents` (seeded in Milestone 1.4).
   - For each document, read the markdown file from `source_path`, chunk it, generate embeddings in batch, and upsert into `document_chunks`:
     - Simplest idempotent strategy: within a single transaction per document, delete existing `document_chunks` for `document.id` and bulk-insert the fresh chunks with `content_tsv = func.to_tsvector("english", content)`.
   - Expose `if __name__ == "__main__": run_ingest()`.

## Verify

```bash
cd backend
uv run python -m app.services.ingest
docker compose exec db psql -U entops -d entops -c "SELECT d.title, count(c.id) AS chunks FROM documents d JOIN document_chunks c ON c.document_id = d.id GROUP BY d.title;"
```
Expect 5 documents with ~5–15 chunks each and zero NULL embeddings or `content_tsv` values.
