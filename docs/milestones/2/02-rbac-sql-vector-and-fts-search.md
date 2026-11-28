# 2.2 SQL-Enforced RBAC Vector & Full-Text Search

**Objective:** Implement both dense semantic search (`pgvector`) and sparse lexical search (Postgres FTS) with **mandatory SQL-level RBAC filtering** so unauthorized chunks never leave PostgreSQL.

## Steps

1. **Define retrieval result dataclasses/schemas** in `backend/app/schemas/retrieval.py`:
   - `RetrievedChunk`: `chunk_id`, `document_id`, `document_title`, `source_path`, `classification`, `chunk_index`, `page_number`, `content`, `vector_score` (optional), `fts_score` (optional), `rrf_score` (optional), `rerank_score` (optional).
   - `SearchRequest`: `query: str`, `mode: Literal["hybrid", "vector", "lexical"] = "hybrid"`, `top_k: int = Field(default=5, ge=1, le=20)`, `use_rerank: bool = True`.
   - `SearchResponse`: `query`, `mode`, `results: list[RetrievedChunk]`, `total_candidates: int`.

2. **Implement SQL-enforced RBAC dense vector search** in `backend/app/services/retrieval.py`:
   - Function `vector_search(db: Session, query_embedding: list[float], user_roles: list[str], limit: int = 20) -> list[RetrievedChunk]`:
   - Join `DocumentChunks` with `Documents`.
   - **Mandatory RBAC predicate in SQL `WHERE`:** `Documents.allowed_roles.overlap(user_roles)` (PostgreSQL `&&` array overlap operator, backed by the GIN index `ix_documents_allowed_roles`).
   - Order by cosine distance: `DocumentChunks.embedding.cosine_distance(query_embedding)` ascending.
   - Compute similarity score `1.0 - cosine_distance`.
   - Return top `limit` authorized chunks.

3. **Implement SQL-enforced RBAC lexical FTS search** in `backend/app/services/retrieval.py`:
   - Function `lexical_search(db: Session, query: str, user_roles: list[str], limit: int = 20) -> list[RetrievedChunk]`:
   - Build query with `func.websearch_to_tsquery("english", query)`.
   - Filter with **both**:
     - `Documents.allowed_roles.overlap(user_roles)` (RBAC in SQL!)
     - `DocumentChunks.content_tsv.op("@@")(ts_query)` (uses GIN index `ix_document_chunks_content_tsv`).
   - Rank with `func.ts_rank_cd(DocumentChunks.content_tsv, ts_query)` descending.
   - Return top `limit` authorized chunks.

4. **Defense-in-depth guard:**
   - If `user_roles` is empty, return `[]` immediately without hitting the DB.

## Verify

Run a quick Python check in `backend/` comparing `vector_search` and `lexical_search` for query `"ERR-402"` vs `"executive severance"` as Astrid (`["employee", "sales"]`) vs Björn (`["employee", "hr"]`) vs Freja (`["employee", "engineering"]`).
