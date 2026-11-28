# EnterpriseOps-AI

EnterpriseOps-AI is a full-stack, permission-aware knowledge and operations agent for **NordicWorks Group** (a fictional Nordic industrial company serving Sales, Support, Engineering, HR, and Management).

It demonstrates production AI engineering practices: enforcing role-based access control (RBAC) **in SQL before retrieval or tool execution** so unauthorized data never reaches the LLM, combining hybrid vector + lexical search with reranking, exposing operational tools via MCP, requiring human-in-the-loop (HITL) approval for state-changing actions, and verifying quality and security through automated evaluations.

## Project Status

- **Stage:** Architecture locked — ready for Day 1 implementation.
- **Target Timeline:** 7-day build (~63 hours).

## Core Capabilities

- **Permission-Aware Hybrid RAG:** Document-level RBAC enforced directly in PostgreSQL queries before context reaches the model. Combines `pgvector` dense semantic search and PostgreSQL full-text search (lexical/BM25-style) via **Reciprocal Rank Fusion (RRF)** plus a reranking step.
- **Structured Citations:** Server-validated citations linked to exact authorized documents, pages, and chunks.
- **Bounded Agent & MCP Tools:** Bounded agent orchestration (Google ADK) connected to typed operational read/write tools exposed via **FastMCP**.
- **Human-in-the-Loop (HITL) Write Actions:** State-changing actions (e.g., adding a CRM note) are persisted in a Postgres `pending_actions` table, previewed in the UI, explicitly approved or rejected by the user, re-authorized server-side on confirmation, and recorded in an audit log.
- **Dual-Cloud LLM Portability:** Thin provider abstraction supporting **Google Vertex AI (Gemini)** as primary and **Azure OpenAI / Microsoft Foundry** as a swappable provider.
- **Interactive React + TypeScript Frontend:** Persona/role switcher (Sales, HR, Engineering, Manager), SSE token streaming, clickable inline citations, HITL approval cards, and a retrieval/tool-call debug drawer.
- **Observability & Automated Evals:** End-to-end tracing via **Langfuse** and a `pytest` evaluation suite benchmarking lexical vs. vector vs. hybrid retrieval, citation accuracy, faithfulness, and permission-leakage resistance—gated in GitHub Actions CI.

## Security Principles

1. **Policy before model:** Authorization is evaluated deterministically in application and SQL code before retrieval or tool execution.
2. **Server-side identity:** Active user identity and roles come strictly from server-verified JWTs; client-supplied role overrides are rejected.
3. **Strict context isolation:** Unauthorized chunks and protected metadata never enter the LLM context window.
4. **Zero trust for model outputs:** Responses, citations, and tool arguments are validated against Pydantic schemas and user scopes.
5. **Confirmed mutations:** Write operations require explicit user confirmation against a server-stored pending action, followed by permission re-verification and audit logging.
6. **Synthetic data only:** All employees, customers, orders, documents, and CRM notes for NordicWorks Group are fictional.

## Technology Stack

- **Backend API & Validation:** Python, FastAPI, Pydantic, SSE streaming.
- **Agent Orchestration & Tools:** Google ADK, FastMCP.
- **LLM & Embeddings:** Google Vertex AI (Gemini) + swappable Azure OpenAI adapter.
- **Database & Retrieval:** PostgreSQL with `pgvector`, PostgreSQL Full-Text Search (`tsvector`/`ts_rank_cd`), RRF, and reranking.
- **Frontend:** React, TypeScript, Vite, Tailwind CSS.
- **Observability & Evals:** Langfuse, `pytest`, GitHub Actions CI.
- **Deployment (Low/Zero-Cost):** Docker Compose (local), GCP Cloud Run (backend), Neon/Supabase free-tier Postgres with `pgvector` (database), Vercel or Cloudflare Pages (frontend).

## Repository Structure (Planned)

```text
entops-ai/
├── backend/          # FastAPI app, ADK agent, FastMCP server, RAG pipeline, auth
├── frontend/         # React + TypeScript + Vite + Tailwind UI
├── evals/            # Golden datasets, retrieval benchmarks, security/leakage evals
├── data/             # Synthetic NordicWorks documents & seed scripts
├── .github/workflows/# CI pipeline (pytest + eval regression suite)
└── docker-compose.yml
```

## 7-Day Delivery Plan

- **Day 1 — Foundation & Auth:** Monorepo setup, Docker Postgres (`pgvector`), schema & migrations, synthetic NordicWorks dataset, server-side JWT persona auth.
- **Day 2 — Permission-Aware Hybrid RAG:** Document ingestion pipeline (chunking, embeddings, `tsvector`), SQL-enforced RBAC hybrid search (Vector + FTS + RRF + Rerank).
- **Day 3 — Streaming API & Dual-Cloud Adapter:** FastAPI SSE chat endpoint, structured citation validation, Vertex AI + Azure OpenAI provider interface.
- **Day 4 — Agent & FastMCP Tools:** Bounded Google ADK orchestration, FastMCP read tools (customers/orders), HITL CRM-note workflow (`pending_actions` + audit log).
- **Day 5 — React + TypeScript UI:** Role switcher, streaming chat, clickable citation inspector, HITL approval card, and retrieval/tool trace drawer.
- **Day 6 — Observability & Automated Evals:** Langfuse tracing, `pytest` eval suite comparing Vector vs. Lexical vs. Hybrid retrieval, citation accuracy, and permission-leakage checks.
- **Day 7 — Cloud Deployment & Polish:** Deploy to GCP Cloud Run + Neon Postgres + Vercel, wire GitHub Actions CI, add architecture diagram and eval benchmark results.

## Scope Boundaries (v1 Non-Goals)

- No enterprise SSO/OAuth IdP integration (seeded demo personas with real server-side JWTs are used instead).
- No arbitrary code execution, unrestricted web browsing, or custom model fine-tuning.
- No heavy infrastructure (Kubernetes, Kafka, Redis, Elasticsearch) or idle-cost managed DBs (Cloud SQL avoided in favor of serverless Postgres).
- No third backend language (e.g., Go) in v1 to keep focus tight; optional post-v1 stretch goal.
