# Milestone 2: Permission-Aware Hybrid RAG (Day 2)

**Goal:** Build the end-to-end ingestion and retrieval engine: chunk NordicWorks markdown documents, generate 768-dim embeddings and Postgres `tsvector` indexes, enforce document-level RBAC directly in SQL before retrieval, combine dense + lexical results with Reciprocal Rank Fusion (RRF) + reranking, and verify zero cross-role leakage with `pytest`.

**Target Effort:** ~9 hours

## Subchunks (Execute in Order)

1. [01-chunking-and-ingestion-pipeline.md](01-chunking-and-ingestion-pipeline.md) — Heading-aware markdown chunker, 768-dim embedding provider (Vertex AI / Gemini + local deterministic fallback), `to_tsvector`, idempotent ingestion CLI.
2. [02-rbac-sql-vector-and-fts-search.md](02-rbac-sql-vector-and-fts-search.md) — SQL-enforced RBAC (`allowed_roles && :user_roles`) dense `pgvector` cosine search and sparse Postgres Full-Text Search (`ts_rank_cd`).
3. [03-hybrid-rrf-and-reranking.md](03-hybrid-rrf-and-reranking.md) — Reciprocal Rank Fusion (RRF), lightweight reranking stage, and per-chunk score breakdown for debugging and evals.
4. [04-retrieval-api-and-milestone2-tests.md](04-retrieval-api-and-milestone2-tests.md) — `POST /retrieval/search` endpoint with `retrieval` audit logging and Milestone 2 `pytest` suite proving RBAC isolation across all 5 personas.

## Milestone 2 Done Criteria

- Running the ingestion script populates `document_chunks` with valid 768-dim `embedding` vectors and `content_tsv` for all 5 NordicWorks documents idempotently.
- Every retrieval query enforces `documents.allowed_roles && :user_roles` in SQL before returning rows.
- `POST /retrieval/search` supports `mode: "hybrid" | "vector" | "lexical"` and returns structured chunks with document metadata and score breakdowns.
- Sales, Engineering, and Support receive **0 chunks** from HR compensation or Management M&A docs; HR receives salary bands; Management can access all docs.
- All Milestone 1 + Milestone 2 `pytest` tests and `ruff check .` pass.
