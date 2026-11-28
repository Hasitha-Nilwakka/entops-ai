# 2.3 Hybrid Reciprocal Rank Fusion (RRF) & Reranking

**Objective:** Fuse dense vector and sparse lexical rankings via Reciprocal Rank Fusion (RRF), add a lightweight reranking stage, and expose full score transparency for the UI debug drawer and eval benchmarks.

## Steps

1. **Implement Reciprocal Rank Fusion (RRF)** in `backend/app/services/retrieval.py`:
   - Function `fuse_rrf(vector_results: list[RetrievedChunk], lexical_results: list[RetrievedChunk], k: int = 60) -> list[RetrievedChunk]`:
   - For each unique `chunk_id` appearing in either list, compute:
     $$\text{RRF}(d) = \sum_{r \in \{\text{vector}, \text{lexical}\}} \frac{1}{k + \text{rank}_r(d)}$$
     (1-based rank; if a chunk only appears in one list, only that term contributes).
   - Preserve both `vector_score` and `fts_score` alongside the computed `rrf_score`.
   - Sort descending by `rrf_score`.

2. **Add a lightweight reranker** in `backend/app/services/reranker.py`:
   - Function `rerank_chunks(query: str, chunks: list[RetrievedChunk], top_k: int) -> list[RetrievedChunk]`:
   - Support two configurable modes (`RERANKER_MODE=lexical_boost` or `gemini`):
     - `lexical_boost` (fast, \$0 default for local/CI): combines normalized RRF score + exact phrase/code boost (e.g., exact SKU `SKU-ND-X400-M`, fault code `ERR-402`, or policy ID `NW-SAFE-09` matches) so hybrid queries with exact identifiers rank #1.
     - `gemini` (optional cloud rerank): calls Gemini Flash with structured JSON output to score top-10 candidate relevance `0.0–1.0` against the query.
   - Populate `rerank_score` on each returned chunk and slice to `top_k`.

3. **Create the unified `search_knowledge(...)` orchestrator** in `backend/app/services/retrieval.py`:
   - Accepts `db`, `query`, `user_roles`, `mode` (`"hybrid"`, `"vector"`, `"lexical"`), `top_k`, `use_rerank`.
   - Dispatches to vector-only, lexical-only, or hybrid (vector + lexical -> RRF -> optional rerank).
   - Always enforces `user_roles` in SQL before fusion or reranking.

## Verify

Test exact-code queries (`"ERR-402"`, `"SKU-ND-X400-M"`, `"NW-SAFE-09"`) and conceptual queries (`"how much can I spend on a home office chair?"`) and confirm `hybrid` ranks the right chunk #1 with visible `vector_score`, `fts_score`, `rrf_score`, and `rerank_score`.
