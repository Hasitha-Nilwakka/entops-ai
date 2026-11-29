# Learn & Implement: Idempotent Document Ingestion CLI (`ingest.py`)

> **Task Source:** [01-chunking-and-ingestion-pipeline.md](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/docs/milestones/2/01-chunking-and-ingestion-pipeline.md) (Milestone 2.1 — Step 4, GitHub Issue #7)  
> **Estimated Study + Build Time:** ~70 minutes (~25 min reading & tracing, ~45 min coding & verifying against Postgres)  
> **Prerequisites:** [chunking.py](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/backend/app/services/chunking.py) and [embeddings.py](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/backend/app/services/embeddings.py) completed; PostgreSQL container running and seeded via [seed.py](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/backend/app/db/seed.py)  
> **Files You Will Touch:**
> - `backend/app/services/ingest.py` *(create — orchestrates reading seeded `documents`, chunking Markdown files, batch-embedding chunks, computing Postgres `tsvector` indexes, and transactionally loading `document_chunks`)*

### What You Will Master in This Guide
- **Data Ingestion (ETL) Orchestration:** How to connect pure Python services (`chunking.py` + `embeddings.py`) with disk I/O and PostgreSQL (`SQLAlchemy 2.0`) in clean, testable stages.
- **True Idempotency (Avoiding "Zombie Chunks"):** Why running an ingestion script 1 time or 50 times must leave the database in the **exact same clean state**, even when an edited Markdown file shrinks from 16 chunks down to 12!
- **ACID Transactions & Lock Hygiene:** Why senior engineers compute chunks and cloud embeddings *before* starting a `DELETE + INSERT` database transaction so failures never leave 0 chunks and slow API calls never hold database locks.
- **PostgreSQL Full-Text Search (`to_tsvector`) in SQLAlchemy:** What a `TSVECTOR` actually stores under the hood (stemmed root words + positions), and the critical difference between `insert(Model).values(rows)` vs. `session.execute(insert(Model), rows)` when passing SQL functions.
- **CLI Entry Points (`python -m` & `if __name__ == "__main__"`):** How to write modules that work both as terminal CLI tools and as clean importable functions in `pytest`.

---

## 1. What Is This Task Really About? (Plain-English Breakdown)

### The Big Picture
Look at what you have built across Milestone 1 and Milestone 2.1 so far:
1. **Database Metadata (`documents` table):** Seeded by [seed.py](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/backend/app/db/seed.py#L276-L307) with 5 rows—storing each NordicWorks document's `id`, `title`, `source_path` (like `"data/documents/company_handbook.md"`), `classification`, and `allowed_roles`.
2. **The Slicer (`chunking.py`):** Takes raw Markdown text + `title` and returns `list[ChunkDraft]`.
3. **The Vectorizer (`embeddings.py`):** Takes `list[str]` and returns 768-dimensional unit vectors (`list[list[float]]`).

Right now, those three pieces are sitting on the workbench unconnected—and the `document_chunks` table in PostgreSQL still has **0 rows**!

`backend/app/services/ingest.py` is the **assembly-line conductor** that wires everything together: it loops through every row in `documents`, reads the Markdown file from disk, slices it into chunks, generates 768-dim embeddings in one batch per document, asks PostgreSQL to build a full-text keyword index (`to_tsvector('english', content)`) for each chunk, and saves all chunks safely into `document_chunks`.

### Why Must Ingestion Be *Idempotent*? (What Goes Wrong Without It)
**Idempotent** is a fancy math/CS word with a super simple meaning:
> **Running an operation once, twice, or ten times produces the exact same result as running it once—with zero duplicate rows and zero leftover junk.**

Think about what happens in real life if your ingestion script is **not** idempotent (for example, if it blindly does `INSERT INTO document_chunks ...` every time it runs):
- You run `ingest.py` on Monday -> `document_chunks` has **62 rows**.
- On Tuesday, HR fixes a typo in `company_handbook.md` and you run `ingest.py` again -> now `document_chunks` has **124 rows** (every chunk duplicated twice!).
- When a user searches EnterpriseOps-AI, all top 5 search results are identical copies of the same paragraph—and worse, half of them still show Tuesday's **old** outdated policy number!

By wrapping **"delete old chunks for this `document.id` + bulk-insert fresh chunks for this `document.id`"** inside **one atomic database transaction per document**, you can re-run `uv run python -m app.services.ingest` anytime a Markdown file changes, anytime you switch `EMBEDDING_PROVIDER`, or inside automated tests—and `document_chunks` is guaranteed to hold **only** one fresh, clean set of chunks!

### Inputs -> Processing -> Outputs
- **Inputs:**
  - Rows from the PostgreSQL `documents` table (`id`, `title`, `source_path`).
  - Raw `.md` files on disk at `<repo_root>/<document.source_path>`.
- **What Happens Inside (For Each Document):**
  1. Resolve `<repo_root> / document.source_path` and read the UTF-8 Markdown text.
  2. Call `drafts = chunk_markdown(markdown_text, document.title)`.
  3. Call `vectors = embed_texts([d.content for d in drafts], task_type="RETRIEVAL_DOCUMENT")`.
  4. Inside a single database transaction for `document.id`:
     - Execute `DELETE FROM document_chunks WHERE document_id = :doc_id`.
     - Bulk-execute `INSERT INTO document_chunks (...) VALUES (...)` with `embedding = vector` and `content_tsv = func.to_tsvector("english", draft.content)`.
     - Commit! (If anything fails, roll back so the old chunks stay untouched!)
- **Outputs:**
  - Populated `document_chunks` table in PostgreSQL with **zero `NULL` embeddings** and **zero `NULL` `content_tsv` columns**.
  - A clean terminal summary (and typed `IngestSummary` return value) reporting how many documents and total chunks were ingested.

### How It Plugs Into Our Existing Codebase
Let's check every existing file `ingest.py` interacts with:
- **[session.py](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/backend/app/db/session.py#L9):** Provides `SessionLocal`—the exact same SQLAlchemy session factory used in [seed.py](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/backend/app/db/seed.py#L310) (`with SessionLocal() as session:`).
- **[document.py](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/backend/app/models/document.py#L33-L90):** Defines `Documents` (`id`, `title`, `source_path`) and `DocumentChunks` (`id`, `document_id`, `chunk_index`, `page_number`, `content`, `embedding`, `content_tsv`, `tokens_count`).
- **[chunking.py](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/backend/app/services/chunking.py#L197):** Provides `chunk_markdown(markdown_text, document_title) -> list[ChunkDraft]`.
- **[embeddings.py](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/backend/app/services/embeddings.py#L221):** Provides `embed_texts(texts, task_type="RETRIEVAL_DOCUMENT") -> list[list[float]]`.

### Jargon Buster (New Terms Translated to Plain English)

| Term | Plain-English Meaning | Where You'll See It in This Task |
| :--- | :--- | :--- |
| **ETL / Ingestion Pipeline** | **Extract, Transform, Load** — reading raw data (`.md` files), transforming it (chunking + embedding), and loading it into a database (`document_chunks`). | The overall job of `ingest.py`. |
| **Idempotency** | Designing an action so running it multiple times has the exact same effect as running it once (no duplicate rows, no errors on re-run). | Delete-then-insert per `document.id`. |
| **Database Transaction (ACID)** | Grouping multiple SQL statements (`DELETE` + `INSERT`) into an **all-or-nothing** unit: either *both* succeed and are saved (`commit`), or *neither* takes effect (`rollback`). | Per-document commit/rollback in `ingest_document()`. |
| **Zombie / Stale Chunks** | Leftover old chunks (`chunk_index = 14, 15`) that remain in a database when a shortened document (`0..13`) is updated in-place instead of cleared first. | Prevented by `delete(DocumentChunks).where(...)` before inserting. |
| **Bulk Insert** | Inserting all 15 chunks of a document in **1 single SQL statement** (`INSERT INTO ... VALUES (...), (...), ...`) instead of 15 separate network round-trips to Postgres. | `session.execute(insert(DocumentChunks).values(rows))`. |
| **`TSVECTOR` & Stemming** | Postgres's built-in full-text search data type. `to_tsvector('english', text)` strips filler words, reduces words to root stems (`"running" -> 'run'`), and records word positions for fast keyword search. | `content_tsv = func.to_tsvector("english", draft.content)`. |
| **`if __name__ == "__main__":`** | A Python guard that only runs `run_ingest()` when you execute the file directly (`python -m app.services.ingest`), **not** when another file imports a helper from it. | Bottom of `ingest.py`. |

---

## 2. Real-Life Analogy & Mental Model

### Imagine: Replacing Emergency Procedure Cards on an Airplane
Imagine an airline maintains a laminated binder of safety procedure cards (`document_chunks`) in the cockpit for each aircraft manual (`documents`):

1. **Prepare the New Deck on Your Desk First (Outside the Cockpit):**
   Before touching the binder in the cockpit, you print all the updated cards (`chunk_markdown`) and laminate them with color-coded index tabs (`embed_texts`). Why do this *first*? Because if the printer jams or runs out of ink (e.g., `GEMINI_API_KEY` is invalid or network drops!), the **old laminated cards are still safely inside the cockpit binder**! The plane is never left with an empty binder!
2. **Swap the Whole Section All-at-Once (Atomic Delete + Bulk Insert):**
   Once the complete new deck of 14 cards is ready in your hand, you open the binder ring, pull out the entire old deck of 16 cards for *Manual A* (`DELETE WHERE document_id = A`), drop in all 14 new cards at once (`INSERT VALUES ...`), and snap the ring shut (`session.commit()`).
   - Because you pulled out the entire old deck first, old Cards `#15` and `#16` don't linger at the back confusing pilots (**zero zombie chunks**!).
   - If someone bumps your elbow mid-swap, you put the original deck right back (**`session.rollback()`**!).

### Real-Life -> Code Mapping

| In Real Life (Cockpit Binder Swap) | In Our Codebase (`ingest.py`) | Why They Work the Same Way |
| :--- | :--- | :--- |
| **Master Manual Checklist** | `SELECT * FROM documents` | Tells us which 5 manuals exist and where their source `.md` files live. |
| **Printing & Laminating at Your Desk First** | `chunk_markdown(...)` + `embed_texts(...)` *before* `DELETE` | Does slow CPU/network work *outside* the DB write transaction so errors never wipe existing rows. |
| **Pulling Out Old Cards for Manual A** | `delete(DocumentChunks).where(DocumentChunks.document_id == doc.id)` | Removes stale chunks (even if the old version had *more* chunks than the new version). |
| **Dropping All New Cards in Together** | `insert(DocumentChunks).values(rows)` | Sends one fast multi-row SQL `INSERT` instead of looping 15 separate `INSERT`s. |
| **Snapping the Binder Ring Shut** | `session.commit()` (with `rollback()` on error) | Makes the swap atomic—other queries see either 100% of the old chunks or 100% of the new chunks, never 0 chunks! |

> [!NOTE]
> **Where the Analogy Stops:** In real life, swapping binder pages physically blocks anyone else from reading the binder for a few seconds. Thanks to PostgreSQL's **MVCC (Multi-Version Concurrency Control)**, concurrent users running search queries can *still* read the old committed chunks with zero waiting right up until the exact microsecond `session.commit()` finishes!

---

## 3. Visual Architecture, Flowcharts & Concrete Data Trace

### 3.1 Complete Milestone 2.1 End-to-End Ingestion Architecture

```mermaid
flowchart LR
    PG_DOC[("Postgres: documents (5 seeded rows)")] -- "1. Load id, title, source_path" --> ING["ingest.py (Orchestrator)"]
    DISK["Disk: data/documents/*.md"] -- "2. Read UTF-8 Markdown" --> ING
    ING -- "3. Raw text + title" --> CHK["chunking.py (chunk_markdown)"]
    CHK -- "list[ChunkDraft]" --> ING
    ING -- "4. Batch [d.content ...]" --> EMB["embeddings.py (embed_texts)"]
    EMB -- "list[list[float]] (768-dim)" --> ING
    ING -- "5. Atomic DELETE + Bulk INSERT (+ to_tsvector)" --> PG_CHK[("Postgres: document_chunks (Vectors + FTS)")]
```

---

### 3.2 Per-Document Transaction & Failure-Safety Sequence Diagram

Look closely at **when** the database write happens relative to file reading and embedding:

```mermaid
sequenceDiagram
    participant CLI as run_ingest()
    participant FS as Disk (.md files)
    participant CPU as chunking + embeddings
    participant DB as PostgreSQL (Session)

    CLI->>DB: SELECT * FROM documents ORDER BY source_path
    DB-->>CLI: [doc_1, doc_2, doc_3, doc_4, doc_5]

    loop For each document
        CLI->>FS: Read REPO_ROOT / doc.source_path
        FS-->>CLI: markdown_text
        CLI->>CPU: chunk_markdown(markdown_text, doc.title)
        CPU-->>CLI: drafts (list[ChunkDraft])
        CLI->>CPU: embed_texts([d.content for d in drafts])
        CPU-->>CLI: vectors (list[list[float]])
        Note over CLI,DB: Only touch DB AFTER chunks & embeddings succeeded!
        CLI->>DB: DELETE FROM document_chunks WHERE document_id = doc.id
        CLI->>DB: INSERT INTO document_chunks VALUES (..., to_tsvector('english', content))
        alt Both DELETE & INSERT succeed
            CLI->>DB: COMMIT
        else Any DB error occurs
            CLI->>DB: ROLLBACK (Old chunks remain intact!)
        end
    end
```

---

### 3.3 Why Delete-Then-Insert Beats Naive Upsert (The "Zombie Chunk" Problem)

```mermaid
flowchart TD
    Old["Run 1 (Monday): handbook.md has 16 chunks (index 0..15)"] --> Edit["HR shortens Section 9 -> handbook.md now has 14 chunks (index 0..13)"]
    Edit --> Bad["Naive Upsert (ON CONFLICT chunk_index DO UPDATE)"]
    Edit --> Good["Our Strategy (Transactional DELETE for doc.id + Bulk INSERT)"]

    Bad --> Zombie["Updates 0..13, but leaves old chunks #14 & #15 alive forever! (ZOMBIE DATA BUG)"]
    Good --> Clean["Deletes all old rows for doc.id, inserts 0..13 -> Exactly 14 fresh chunks!"]
```

---

### 3.4 Concrete Data Trace (Watch One Seeded Document Become Database Rows!)

Let's trace what happens to **1 real row** from your `documents` table during `run_ingest()`:

```text
══════════════════════════════════════════════════════════════════════════════
STAGE 0 — Seeded Row Loaded from `documents` Table
══════════════════════════════════════════════════════════════════════════════
Documents(
    id          = UUID("9c2e8a14-..."),
    title       = "NordicWorks Group — Engineering & Support Incident Runbook (NordOS & Field Hardware)",
    source_path = "data/documents/engineering_incident_runbook.md",
    department  = Department.ENGINEERING,
    classification = Classification.CONFIDENTIAL,
    allowed_roles  = ["engineering", "support", "management"],
)

   │  1. Resolve path: REPO_ROOT / "data/documents/engineering_incident_runbook.md"
   │  2. drafts  = chunk_markdown(md_text, doc.title)   -> 14 ChunkDraft objects
   │  3. vectors = embed_texts([d.content for d in drafts], task_type="RETRIEVAL_DOCUMENT")
   │               -> 14 unit vectors of 768 floats each
   ▼
══════════════════════════════════════════════════════════════════════════════
STAGE 1 — Row Dict Built in Python for Draft #0 (Ready for SQLAlchemy Insert)
══════════════════════════════════════════════════════════════════════════════
{
    "id":           UUID("f47ac10b-..."),               # fresh uuid4()
    "document_id":  UUID("9c2e8a14-..."),               # FK -> documents.id
    "chunk_index":  0,
    "page_number":  None,
    "content":      "Document: NordicWorks Group — Engineering & Support Incident Runbook...\n"
                    "Section: Overview\n\n"
                    "**Document ID:** NW-DOC-004 ...",
    "embedding":    [-0.0412, 0.0881, ..., 0.0193],     # 768 floats (norm = 1.0)
    "content_tsv":  func.to_tsvector("english", draft.content),  # SQL expression!
    "tokens_count": 134,
}

   │  4. DELETE FROM document_chunks WHERE document_id = '9c2e8a14-...'
   │  5. INSERT INTO document_chunks (...) VALUES (...14 rows...)
   │  6. COMMIT
   ▼
══════════════════════════════════════════════════════════════════════════════
STAGE 2 — Resulting Row Stored Inside PostgreSQL `document_chunks`
══════════════════════════════════════════════════════════════════════════════
id           | f47ac10b-...
document_id  | 9c2e8a14-...
chunk_index  | 0
embedding    | [-0.0412,0.0881,...,0.0193]              (indexed by HNSW ix_document_chunks_embedding!)
content_tsv  | '402':26 '519':28 'diagnostics':24 'engineering':5 'err':25,27 'firmware':20 'rollback':21 ...
                                                        (indexed by GIN ix_document_chunks_content_tsv!)
tokens_count | 134
```

Look at `content_tsv` in Stage 2: PostgreSQL automatically parsed your `content` string into stemmed search lexemes (`'err':25,27`, `'firmware':20`, `'rollback':21`) and indexed them in the GIN index `ix_document_chunks_content_tsv`—ready for instant lexical search in Milestone 2.2!

---

## 4. Deep Dive: Core Programming Concepts Behind This Task

### Concept A: How `func.to_tsvector("english", text)` Works—and a Huge SQLAlchemy 2.0 Gotcha!
In Milestone 2.2, we will run **Hybrid Search**, combining:
- **Vector Search (`embedding`):** Great at concepts and synonyms (*"recover from voltage spike"*).
- **Full-Text Search (`content_tsv`):** Unbeatable at exact part numbers, error codes, and names (*`"ERR-402"`*, *`"SKU-ND-X400-W"`*, *`"FjordRobotics"`*).

Instead of computing `tsvector` in Python, we let PostgreSQL compute it natively during `INSERT` using SQLAlchemy's `func.to_tsvector("english", draft.content)`.

> [!WARNING]
> **The #1 SQLAlchemy Bulk-Insert Gotcha When Using `func.to_tsvector(...)`!**  
> SQLAlchemy 2.0 has two similar-looking ways to insert a list of dictionaries `rows`:
>
> ```python
> # ❌ WAY 1 (CRASHES with SQL functions!): Passing `rows` as the 2nd arg to `execute()`
> session.execute(insert(DocumentChunks), rows)
> # Why it crashes: SQLAlchemy sends `rows` straight to the psycopg driver's `executemany()`,
> # which only accepts plain Python ints/strings/lists—NOT a SQLAlchemy `func.to_tsvector()` object!
>
> # ✅ WAY 2 (WORKS PERFECTLY!): Passing `rows` inside `.values(rows)`!
> stmt = insert(DocumentChunks).values(rows)
> session.execute(stmt)
> # Why it works: SQLAlchemy compiles ONE multi-row SQL statement where `to_tsvector('english', ...)`
> # is embedded directly inside the SQL `VALUES (...)` clause!
> ```
> Notice in [seed.py](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/backend/app/db/seed.py#L83-L89) you *already* used `.values(rows)` (`pg_insert(Users).values(rows)`). Sticking to `insert(DocumentChunks).values(rows)` avoids that `executemany` trap completely!

---

### Concept B: Resolving `source_path` Reliably Regardless of Current Working Directory (`cwd`)
Look at what is stored in `Documents.source_path` in PostgreSQL:
```text
"data/documents/company_handbook.md"
```
That path is relative to the **repository root** (`entops-ai/`).
Now look at the verification command in Milestone 2.1:
```bash
cd backend
uv run python -m app.services.ingest
```
When you `cd backend`, Python's current working directory (`Path.cwd()`) is `entops-ai/backend/`! If your code wrote `Path(doc.source_path).read_text()`, Python would look for `entops-ai/backend/data/documents/company_handbook.md`—which does not exist—and crash with `FileNotFoundError`!

Instead, anchor against `__file__` (the exact disk location of `backend/app/services/ingest.py`), just like [config.py](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/backend/app/core/config.py#L10) and [seed.py](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/backend/app/db/seed.py#L278):
```text
__file__        -> <repo_root>/backend/app/services/ingest.py
.parents[0]     -> <repo_root>/backend/app/services
.parents[1]     -> <repo_root>/backend/app
.parents[2]     -> <repo_root>/backend
.parents[3]     -> <repo_root>  ✅ Always points to entops-ai/ no matter where you run from!
```

---

### Concept C: Dependency-Injectable Sessions (`session: Session | None = None`)
Look at `run_ingest(session: Session | None = None) -> IngestSummary`:
- When you run from the terminal (`uv run python -m app.services.ingest`), `run_ingest()` is called with no arguments (`session=None`), so it opens its own `with SessionLocal() as db:` context and closes it cleanly when finished.
- When you write automated `pytest` tests later in Milestone 2.4, a test can optionally pass its own `session` (`run_ingest(session=test_db)`) without having to monkeypatch globals! Supporting `session: Session | None = None` takes 4 lines of code and makes testing effortless.

---

### Concept D: Why `if __name__ == "__main__":` Exists in Python
Whenever Python loads a `.py` file, it sets a hidden built-in variable called `__name__`:
- **When executed directly** (`uv run python -m app.services.ingest`): Python sets `__name__ == "__main__"`.
- **When imported by another module** (`from app.services.ingest import run_ingest` inside `test_milestone2.py`): Python sets `__name__ == "app.services.ingest"`.

Without `if __name__ == "__main__":`, simply *importing* `ingest.py` in a test file would immediately wipe and re-ingest your entire database at import time! Putting `run_ingest()` inside `if __name__ == "__main__":` separates **defining** tools from **running** the CLI script.

---

## 5. Step-by-Step Guided Implementation

> [!IMPORTANT]
> **How to Use This Section:** Build `backend/app/services/ingest.py` step by step (either on your own following Steps 1 -> 5 below, or stage-by-stage with `@[.agents/agents/implementor.md]`). Run each Micro-Checkpoint to verify as you go!

---

### Step 1: Create `ingest.py` Imports, `REPO_ROOT`, and `IngestSummary`
- **Target File:** `backend/app/services/ingest.py`
- **Goal of This Step:** Set up clean imports, compute `REPO_ROOT` reliably from `__file__`, and define a typed `@dataclass(slots=True)` `IngestSummary` to report ingestion results cleanly.

#### Building Blocks & Imports
- `from dataclasses import dataclass, field` — Typed return summary for CLI & tests.
- `from pathlib import Path` — Cross-platform file path resolution.
- `from uuid import uuid4` — Generates primary keys for new `DocumentChunks` rows.
- `from sqlalchemy import delete, func, insert, select` and `from sqlalchemy.orm import Session` — SQLAlchemy 2.0 query builders.
- `from app.db.session import SessionLocal` — Database session factory.
- `from app.models.document import DocumentChunks, Documents` — ORM table models.
- `from app.services.chunking import chunk_markdown` and `from app.services.embeddings import embed_texts` — Your Milestone 2.1 services!

#### How to Implement It
1. Compute `REPO_ROOT`:
   ```python
   REPO_ROOT = Path(__file__).resolve().parents[3]
   ```
2. Define `IngestSummary`:
   ```python
   @dataclass(slots=True)
   class IngestSummary:
       documents_processed: int = 0
       total_chunks: int = 0
       chunks_per_document: dict[str, int] = field(default_factory=dict)
   ```
   *(Quick Python tip: Why `field(default_factory=dict)` instead of `= {}`? Python forbids mutable default values like `{}` or `[]` on class attributes—and Ruff's bugbear rule `B` enforces this—because every instance would accidentally share the exact same dictionary in memory! `default_factory=dict` creates a fresh `{}` for each new `IngestSummary()`.)*

#### Micro-Checkpoint (Test Step 1 Now!)
```bash
cd backend && uv run python -c "from app.services.ingest import IngestSummary, REPO_ROOT; print(REPO_ROOT, (REPO_ROOT / 'data/documents/manifest.json').is_file(), IngestSummary())"
```
*Expected output:* Prints the path to `.../entops-ai`, `True`, and `IngestSummary(documents_processed=0, total_chunks=0, chunks_per_document={})`.

---

### Step 2: Implement `_read_document_markdown(source_path: str) -> str`
- **Target File:** `backend/app/services/ingest.py`
- **Goal of This Step:** Safely resolve a `Documents.source_path` string against `REPO_ROOT`, validate the file exists on disk, and return its UTF-8 Markdown contents.

#### How to Implement It
1. Write `_read_document_markdown(source_path: str) -> str`:
   - Handle both relative paths (`"data/documents/company_handbook.md"`) and already-absolute paths cleanly:
     ```python
     candidate = Path(source_path)
     file_path = candidate if candidate.is_absolute() else REPO_ROOT / candidate
     ```
   - Check `if not file_path.is_file():` and raise a descriptive `FileNotFoundError(f"Document markdown file not found at: {file_path}")`.
   - Return `file_path.read_text(encoding="utf-8")`.

#### Common Beginner Pitfalls ("If You See This Error...")
- **Pitfall 1 — Omitting `encoding="utf-8"`:** Our NordicWorks docs contain em-dashes (`—`), Nordic characters (`Göteborg`, `København`, `Søren`, `Björn`, `Øresund`), and math symbols (`±`, `°C`). On Windows or minimal locales where default encoding isn't UTF-8, omitting `encoding="utf-8"` raises `UnicodeDecodeError`!

#### Micro-Checkpoint (Test Step 2 Now!)
```bash
cd backend && uv run python -c "from app.services.ingest import _read_document_markdown; txt = _read_document_markdown('data/documents/company_handbook.md'); print('Loaded chars:', len(txt))"
```
*Expected output:* `Loaded chars:` followed by ~11,000+ characters.

---

### Step 3: Implement Per-Document Transactional Upsert `ingest_document(...)`
- **Target File:** `backend/app/services/ingest.py`
- **Goal of This Step:** Read, chunk, and embed **one** `Documents` row in memory first, then replace its `DocumentChunks` rows inside a single atomic database transaction with `content_tsv = func.to_tsvector("english", draft.content)`.

#### How to Implement It
Write `ingest_document(session: Session, document: Documents) -> int`:
1. **Phase A — Prepare Chunks & Vectors Outside the DB Write:**
   - `markdown_text = _read_document_markdown(document.source_path)`
   - `drafts = chunk_markdown(markdown_text, document.title)`
   - `embeddings = embed_texts([d.content for d in drafts], task_type="RETRIEVAL_DOCUMENT")`
   - Sanity-check `if len(embeddings) != len(drafts): raise RuntimeError(...)`.
2. **Phase B — Build Row Payload Dictionaries:**
   ```python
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
       for draft, vector in zip(drafts, embeddings, strict=True)
   ]
   ```
3. **Phase C — Atomic Delete + Bulk Insert Transaction:**
   ```python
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
   ```
   *(Notice two smart details here:*
   - *`if rows:` guards against executing an empty `INSERT INTO document_chunks VALUES ()`, which is invalid SQL if a Markdown file were ever blank!*
   - *`except Exception: session.rollback(); raise` guarantees that if the `INSERT` fails for any reason, the `DELETE` is immediately undone and the session isn't left in a broken `"PendingRollbackError"` state!)*
4. Return `len(rows)`.

#### Common Beginner Pitfalls ("If You See This Error...")
- **Pitfall 1 — Writing `session.execute(insert(DocumentChunks), rows)` Instead of `session.execute(insert(DocumentChunks).values(rows))`:** Remember Concept A! Because `content_tsv` holds `func.to_tsvector(...)`, you **must** use `.values(rows)`.
- **Pitfall 2 — Forgetting `if rows:` Before `insert(...).values(rows)`:** Passing an empty list `[]` to `.values([])` generates invalid SQL (`INSERT INTO document_chunks DEFAULT VALUES`) that fails on non-nullable columns!

#### Micro-Checkpoint (Test Step 3 Dry-Check!)
```bash
cd backend && uv run ruff check app/services/ingest.py
```
*Expected output:* `All checks passed!`

---

### Step 4: Implement Orchestrator `run_ingest(...)`
- **Target File:** `backend/app/services/ingest.py`
- **Goal of This Step:** Query all seeded `Documents` in deterministic order, ingest each one via `ingest_document(...)`, populate `IngestSummary`, and print clear progress output.

#### How to Implement It
1. Write a private helper `_ingest_all_with_session(session: Session) -> IngestSummary`:
   - Query all documents deterministically:
     ```python
     documents = list(
         session.scalars(select(Documents).order_by(Documents.source_path)).all()
     )
     ```
   - If `not documents`: print a helpful hint (`"No documents found in database. Run 'uv run python -m app.db.seed' first."`) and return `IngestSummary()`.
   - Initialize `summary = IngestSummary()`.
   - Loop `for doc in documents:`:
     - `chunk_count = ingest_document(session, doc)`
     - `summary.documents_processed += 1`
     - `summary.total_chunks += chunk_count`
     - `summary.chunks_per_document[doc.title] = chunk_count`
     - Print a clean progress line: `print(f"  [OK] {doc.source_path} -> {chunk_count} chunks")`
   - Print total summary:
     `print(f"Ingestion complete: {summary.documents_processed} documents, {summary.total_chunks} total chunks.")`
   - Return `summary`.
2. Write public `run_ingest(session: Session | None = None) -> IngestSummary`:
   - If `session is not None`, return `_ingest_all_with_session(session)`.
   - Otherwise open `with SessionLocal() as db:` and return `_ingest_all_with_session(db)`.

---

### Step 5: Add CLI Entry Point & Verify Double-Run Idempotency Against PostgreSQL!
- **Target File:** `backend/app/services/ingest.py`
- **Goal of This Step:** Expose `if __name__ == "__main__": run_ingest()` and prove against live PostgreSQL that running ingestion **twice in a row** produces identical chunk counts with zero `NULL` embeddings or `content_tsv` values.

#### How to Implement It
At the bottom of `backend/app/services/ingest.py`, add:
```python
if __name__ == "__main__":
    run_ingest()
```

#### Micro-Checkpoint (Run Full Ingestion Twice & Inspect PostgreSQL!)
Run these commands from `backend/`:
```bash
cd backend
uv run python -m app.services.ingest
uv run python -m app.services.ingest  # Run a 2nd time to prove idempotency!
```
Then inspect PostgreSQL directly:
```bash
docker compose exec db psql -U entops -d entops -c "
SELECT d.title,
       count(c.id) AS chunks,
       count(*) FILTER (WHERE c.embedding IS NULL) AS null_embeddings,
       count(*) FILTER (WHERE c.content_tsv IS NULL) AS null_tsvectors
FROM documents d
JOIN document_chunks c ON c.document_id = d.id
GROUP BY d.title
ORDER BY d.title;
"
```
*Expected output:*
- All **5 NordicWorks documents** appear with **~8–16 chunks each**.
- Run #1 and Run #2 report the **exact same total chunk count** (zero duplication!).
- `null_embeddings = 0` and `null_tsvectors = 0` across every single row!

---

### Final End-to-End Verification Checklist
- [ ] **Linter passes cleanly across all backend files:** `cd backend && uv run ruff check .`
- [ ] **Milestone 1 test suite passes:** `cd backend && uv run pytest -v`
- [ ] **Idempotency verified:** Running `uv run python -m app.services.ingest` twice produces identical `total_chunks` in `document_chunks`.
- [ ] **Zero NULL vectors or FTS columns:** Verified via SQL query above (`null_embeddings = 0`, `null_tsvectors = 0`).

---

## 6. Check Your Understanding (Questions for You!)

Write your answers directly inside the `> ` quote blocks below in your own words—bullet points or casual explanations are great! Try answering before clicking any hint, and let me know whenever you'd like me to review them!

---

### Part A: Core Concepts (In Your Own Words)

#### Q1. What Does "Idempotent" Mean Here?
If an interviewer asks: *"Your resume says you built an idempotent RAG ingestion pipeline—what does idempotent mean in plain English, and what would go wrong in your AI app if ingestion wasn't idempotent?"*, how would you explain it?

<details>
<summary>💡 Need a hint? (Click to expand after trying on your own)</summary>

Think about what happens to `document_chunks` row counts and search results when HR updates a policy document and re-runs `ingest.py` a second or third time.
</details>

**Your answer:**
> 

---

#### Q2. Why Store *Both* `embedding` (`Vector(768)`) and `content_tsv` (`TSVECTOR`)?
In `ingest_document`, every chunk gets **two** search representations saved side-by-side: a 768-float `embedding` AND a PostgreSQL `content_tsv` (`to_tsvector('english', content)`). Give one example of a user query where `embedding` wins, and one example of a user query where `content_tsv` wins!

<details>
<summary>💡 Need a hint? (Click to expand after trying on your own)</summary>

Compare a vague conceptual question using synonyms (*"getting let go as a VP"*) vs. a hyper-specific exact identifier lookup (*`"ERR-519"`* or *`"SKU-SPR-HG2-KIT"`*).
</details>

**Your answer:**
> 

---

#### Q3. What Does `if __name__ == "__main__":` Protect Against?
Why do we wrap `run_ingest()` inside `if __name__ == "__main__":` at the bottom of `ingest.py` instead of just writing `run_ingest()` at the top level of the file?

<details>
<summary>💡 Need a hint? (Click to expand after trying on your own)</summary>

Imagine `tests/test_milestone2.py` runs `from app.services.ingest import IngestSummary`—what does Python execute at import time if `run_ingest()` is sitting unguarded at module level?
</details>

**Your answer:**
> 

---

### Part B: Debugging & "What Would Happen If..."

#### Q4. The "Shrinking Document / Zombie Chunk" Bug
Suppose instead of `DELETE WHERE document_id = doc.id` + `INSERT`, a teammate added a unique constraint on `(document_id, chunk_index)` and used `ON CONFLICT (document_id, chunk_index) DO UPDATE`.
Last month, `sales_pricing_playbook.md` had **12 chunks** (`0..11`). Today, Sales deleted Section 5, so `chunk_markdown()` now returns **9 chunks** (`0..8`). What bug happens in PostgreSQL after running your teammate's upsert?

<details>
<summary>💡 Need a hint? (Click to expand after trying on your own)</summary>

Trace chunks `0..8` (updated!) vs. old chunks `9, 10, 11` from last month—did anything delete `9, 10, 11`? What happens when a Sales rep asks a question about the deleted Section 5?
</details>

**Your answer:**
> 

---

#### Q5. Order of Operations: Why Embed *Before* `DELETE`?
Look at the order inside `ingest_document`:
- **Order A:** `DELETE` old chunks -> call `embed_texts()` over the network -> `INSERT` new chunks -> `COMMIT`.
- **Order B (Ours):** Read file & call `embed_texts()` first -> `DELETE` old chunks -> `INSERT` new chunks -> `COMMIT`.

Even though `ROLLBACK` protects data in both orders if `embed_texts()` crashes, why is **Order B** much healthier for PostgreSQL in production under heavy traffic?

<details>
<summary>💡 Need a hint? (Click to expand after trying on your own)</summary>

Think about **how long PostgreSQL row/table locks are held open**: 2 milliseconds of local SQL in Order B vs. potentially 2–5 seconds of external HTTPS API latency (or network timeouts!) in Order A!
</details>

**Your answer:**
> 

---

#### Q6. The Relative Path (`cwd`) Trap
Why did we write `REPO_ROOT / document.source_path` using `Path(__file__).resolve().parents[3]` instead of simply `Path(document.source_path).read_text(encoding="utf-8")`?

<details>
<summary>💡 Need a hint? (Click to expand after trying on your own)</summary>

Look at the terminal command `cd backend && uv run python -m app.services.ingest`. What folder is `Path.cwd()`, and where does `Path("data/documents/company_handbook.md")` look when resolved relative to `backend/`?
</details>

**Your answer:**
> 

---

### Part C: Engineering Tradeoffs & Interview Readiness

#### Q7. Per-Document Transaction vs. Single Giant All-Documents Transaction
In `run_ingest()`, we commit after **each document** (`ingest_document` commits per `document.id`), rather than wrapping all 500 documents in one giant transaction that only commits at the very end. What are the pros and cons of **per-document transactions** vs. **one all-or-nothing batch transaction** when ingesting 1,000 enterprise manuals?

<details>
<summary>💡 Need a hint? (Click to expand after trying on your own)</summary>

Imagine Document #999 out of 1,000 has a corrupted file or triggers a rate limit after 15 minutes of work: what happens to Documents #1–#998 in each approach, and how easy is it to re-run since our pipeline is idempotent?
</details>

**Your answer:**
> 

---

#### Q8. SQLAlchemy `.values(rows)` vs. `executemany` Bind Parameters
Why did `session.execute(insert(DocumentChunks).values(rows))` work cleanly with `"content_tsv": func.to_tsvector("english", draft.content)`, whereas `session.execute(insert(DocumentChunks), rows)` would fail?

<details>
<summary>💡 Need a hint? (Click to expand after trying on your own)</summary>

Remember *where* `func.to_tsvector(...)` gets evaluated: inside PostgreSQL's SQL parser as part of `VALUES (..., to_tsvector(...))`, versus `psycopg` trying to serialize Python parameter values over the wire.
</details>

**Your answer:**
> 

---

#### Q9. Mutable Default Arguments in Dataclasses (`field(default_factory=dict)`)
In `IngestSummary`, why did Python/Ruff require `chunks_per_document: dict[str, int] = field(default_factory=dict)` instead of `chunks_per_document: dict[str, int] = {}`?

<details>
<summary>💡 Need a hint? (Click to expand after trying on your own)</summary>

When Python evaluates a class definition, how many times is a default value expression evaluated—once at class creation time, or once per new object? What happens if two `IngestSummary()` objects share the exact same `{}` in memory?
</details>

**Your answer:**
> 

---

## 7. Reference Shelf & Quick-Lookup Cheat Sheet

### 7.1 SQLAlchemy 2.0 & PostgreSQL FTS Quick-Syntax Cheat Sheet

| Task / Operation | Exact Python / SQLAlchemy 2.0 Pattern | Notes / Gotchas |
| :--- | :--- | :--- |
| **Select all rows ordered** | `docs = list(session.scalars(select(Documents).order_by(Documents.source_path)).all())` | `session.scalars(...)` unwraps ORM objects directly instead of 1-tuples `(doc,)`. |
| **Delete child rows by FK** | `session.execute(delete(DocumentChunks).where(DocumentChunks.document_id == doc.id))` | Fast set-based SQL `DELETE`; no need to load old chunks into Python memory first! |
| **Bulk insert with SQL `func`** | `session.execute(insert(DocumentChunks).values(rows))` | Always guard `if rows:` first; use `.values(rows)` whenever row dicts contain `func.*` expressions. |
| **Compute English `TSVECTOR`** | `func.to_tsvector("english", draft.content)` | Stems English words and records word positions inside Postgres. |
| **Commit with rollback safety** | `try:`<br>`    ...`<br>`    session.commit()`<br>`except Exception:`<br>`    session.rollback()`<br>`    raise` | Prevents leaving a session in `PendingRollbackError` state if a DB error occurs. |
| **Repo root from `app/services/*.py`** | `REPO_ROOT = Path(__file__).resolve().parents[3]` | `0=services`, `1=app`, `2=backend`, `3=repo root`. |
| **Mutable field on `@dataclass`** | `items: dict[str, int] = field(default_factory=dict)` | Creates a fresh `dict` per instance instead of sharing one mutable dict. |
| **Run module as CLI** | `cd backend && uv run python -m app.services.ingest` | `-m` sets `sys.path` to `backend/` so `from app...` imports work cleanly! |

---

### 7.2 Connected Files in This Repository
- [01-chunking-and-ingestion-pipeline.md](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/docs/milestones/2/01-chunking-and-ingestion-pipeline.md) — Milestone 2.1 specification (completing `ingest.py` finishes all 4 steps of Milestone 2.1 / Issue #7!).
- [seed.py](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/backend/app/db/seed.py#L276-L321) — Reference example in our own codebase showing `SessionLocal()`, `Path(__file__).resolve().parents[3]`, and `.values(rows)` patterns.
- [session.py](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/backend/app/db/session.py) — Defines `engine` and `SessionLocal`.
- [document.py](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/backend/app/models/document.py#L33-L90) — `Documents` and `DocumentChunks` ORM models (`Vector(768)` + `TSVECTOR` + GIN/HNSW indexes).
- [chunking.py](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/backend/app/services/chunking.py) — Produces `list[ChunkDraft]` from Markdown text + title.
- [embeddings.py](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/backend/app/services/embeddings.py) — Produces `list[list[float]]` 768-dim unit vectors from chunk texts.
- [02-rbac-sql-vector-and-fts-search.md](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/docs/milestones/2/02-rbac-sql-vector-and-fts-search.md) — Next subchunk (Milestone 2.2), which queries the exact `embedding` and `content_tsv` columns populated by `ingest.py`!

---

### 7.3 Official Documentation & Further Reading
- **[SQLAlchemy 2.0 ORM Enabled INSERT, UPDATE, and DELETE Statements](https://docs.sqlalchemy.org/en/20/orm/queryguide/dml.html)** — *Best for:* Understanding modern SQLAlchemy 2.0 `insert()`, `delete()`, and bulk DML execution inside `Session`.
- **[PostgreSQL Documentation — Full Text Search (`tsvector` & `to_tsvector`)](https://www.postgresql.org/docs/current/textsearch-controls.html)** — *Best for:* Seeing exactly how PostgreSQL parses English text into lexemes, strips stop words, and stores word positions for `@@` and `ts_rank_cd`.
- **[PostgreSQL Documentation — Transactions & Concurrency (MVCC)](https://www.postgresql.org/docs/current/tutorial-transactions.html)** — *Best for:* Clear intuition on how `COMMIT`, `ROLLBACK`, and atomic visibility work when swapping rows inside a transaction.
- **[Python Docs — `__main__`: Top-Level Code Environment](https://docs.python.org/3/library/__main__.html)** — *Best for:* Official explanation of `python -m package.module` and the `if __name__ == "__main__":` idiom.
