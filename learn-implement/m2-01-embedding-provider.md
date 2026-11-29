# Learn & Implement: Dual-Mode Embedding Provider (`embeddings.py`)

> **Task Source:** [01-chunking-and-ingestion-pipeline.md](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/docs/milestones/2/01-chunking-and-ingestion-pipeline.md) (Milestone 2.1 — Step 3, GitHub Issue #7)  
> **Estimated Study + Build Time:** ~75 minutes (~25 min reading & mental models, ~50 min coding & testing)  
> **Prerequisites:** `chunking.py` completed ([chunking.py](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/backend/app/services/chunking.py)), basic Python lists/loops/math, and `.env` configuration via `pydantic-settings`  
> **Files You Will Touch:**
> - `backend/app/core/config.py` *(update — expose `embedding_provider`, `embedding_model`, `gemini_api_key`, `gcp_project_id`, and `gcp_location` from `.env`)*
> - `.env.example` *(update — document the new `EMBEDDING_PROVIDER`, `EMBEDDING_MODEL`, and `GEMINI_API_KEY` placeholders)*
> - `backend/app/services/embeddings.py` *(create — clean `embed_texts()` and `embed_query()` interface supporting both cloud `google-genai` and deterministic offline `local` mode)*

### What You Will Master in This Guide
- **How Vector Embeddings Actually Work:** How text is translated into **768 floating-point coordinates** so PostgreSQL (`pgvector`) can search by *meaning*, not just exact spelling.
- **Matryoshka Dimensionality (`output_dimensionality=768`) & L2 Normalization:** Why `gemini-embedding-001` lets us request 768 dimensions instead of 3,072, and **why manual L2 unit normalization is essential** when truncating dimensions.
- **Asymmetric RAG Task Types (`RETRIEVAL_DOCUMENT` vs. `RETRIEVAL_QUERY`):** Why short user questions and long policy chunks are embedded slightly differently so they meet in the same vector neighborhood.
- **The Provider / Strategy Pattern (`gemini` / `vertex` vs. `local`):** How production backends switch cleanly between real cloud AI APIs and a zero-credential offline mode via `.env`.
- **Signed Feature Hashing ("The Hashing Trick"):** How to write a 30-line pure-Python local embedder that is 100% deterministic, requires zero downloads, and *genuinely* gives related NordicWorks texts high cosine similarity in offline tests and CI!

---

## 1. What Is This Task Really About? (Plain-English Breakdown)

### The Big Picture
In the previous step, you built [chunking.py](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/backend/app/services/chunking.py), which slices our 5 NordicWorks Markdown manuals into clean, context-stamped `ChunkDraft` objects.

Now look at [document.py](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/backend/app/models/document.py#L74-L76) in our database schema:
```python
content: Mapped[str] = mapped_column(Text)
embedding: Mapped[any] = mapped_column(Vector(768))
```
PostgreSQL cannot measure "meaning similarity" directly on raw English strings. Suppose an engineer types:
> *"How do we recover from a DC voltage spike on a wind turbine drive?"*

Notice the engineer said **"recover"** and **"voltage spike"**, whereas [engineering_incident_runbook.md](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/data/documents/engineering_incident_runbook.md#L20) says **`ERR-402`**, **"Over-Voltage"**, and **"Rollback Procedure"**. Pure keyword matching struggles when humans use synonyms!

An **embedding model** solves this by converting any piece of text—whether a 350-token handbook chunk or a 7-word user question—into a list of **768 decimal numbers** (`list[float]`, like `[0.031, -0.084, 0.119, ...]`). Texts about similar concepts receive **nearby coordinates** in 768-dimensional space, even if they share zero exact words!

Your job in `backend/app/services/embeddings.py` is to build the **single front door** that the rest of EnterpriseOps-AI calls whenever it needs 768-dimensional vectors—both during **document ingestion** (`embed_texts`) and during **live user search** (`embed_query`).

### Why Do We Need *Two* Provider Modes (`gemini`/`vertex` and `local`)?
Imagine what happens if your code **only** works by calling Google's cloud API over the internet:
1. Every time `pytest` runs in GitHub Actions CI (or inside an offline terminal sandbox), tests crash with `401 Missing API Key` or `Network unreachable`!
2. Running tests 50 times a day while coding burns API quota and slows tests down with network latency.
3. A teammate cloning your repo can't even test ingestion locally until they set up cloud billing.

By supporting `EMBEDDING_PROVIDER` in `.env`:
- **`gemini` or `vertex` mode:** Calls Google's real neural embedding model (`gemini-embedding-001` via the official `google-genai` SDK) for high-accuracy semantic understanding in local demos and production.
- **`local` mode:** Uses a fast, 100% deterministic, zero-network **signed feature-hashing** algorithm in pure Python so tests, CI pipelines, and offline development **never fail** and always produce valid 768-dimensional unit vectors!

### Inputs -> Processing -> Outputs
- **Function 1 — Batch Ingestion (`embed_texts`):**
  - **Input:** `texts: list[str]`, `task_type: str = "RETRIEVAL_DOCUMENT"`
  - **Processing:** Checks `settings.embedding_provider`. Splits large lists into safe batches (e.g., 64 texts per call in cloud mode), computes a 768-float vector per text, verifies `len(vec) == 768`, and L2-normalizes every vector to unit length (`1.0`).
  - **Output:** `list[list[float]]` — One 768-float list for each input string, in the exact same order.
- **Function 2 — Single Search Query (`embed_query`):**
  - **Input:** `text: str`
  - **Processing:** Validates `text` isn't blank, then delegates directly to `embed_texts([text], task_type="RETRIEVAL_QUERY")[0]`.
  - **Output:** `list[float]` — A single 768-float vector ready to pass into `pgvector`'s `cosine_distance()` query in Milestone 2.2!

### How It Plugs Into Our Existing Codebase
Let's trace the exact files that touch `embeddings.py`:
1. **[config.py](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/backend/app/core/config.py):** Currently loads `database_url` and JWT settings from `.env` (with `extra="ignore"`). You will add `embedding_provider`, `embedding_model`, `gemini_api_key`, `gcp_project_id`, and `gcp_location` here so `embeddings.py` never touches raw `os.environ` directly.
2. **[chunking.py](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/backend/app/services/chunking.py):** Produces `drafts: list[ChunkDraft]`. Next in `ingest.py` (Step 4), you will simply write:
   `vectors = embed_texts([d.content for d in drafts])`!
3. **[document.py](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/backend/app/models/document.py#L75-L89):** `DocumentChunks.embedding` is defined as `Vector(768)` with an HNSW index using `vector_cosine_ops`! If your function ever returned 1,536 or 3,072 floats instead of **768**, PostgreSQL would immediately reject the `INSERT`!
4. **[pyproject.toml](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/backend/pyproject.toml#L22):** `google-genai>=3.6.1` is **already installed** in `backend/.venv`!

### Jargon Buster (New Terms Translated to Plain English)

| Term | Plain-English Meaning | Where You'll See It in This Task |
| :--- | :--- | :--- |
| **Vector Embedding** | A list of numbers (e.g., 768 floats) representing the *meaning* of a text as coordinates in space, so similar ideas sit close together. | Return type `list[float]` of `embed_query()` and each item of `embed_texts()`. |
| **Dimensionality (`768-dim`)** | How many numbers make up each coordinate list. Just like 2D has `(x, y)` and 3D has `(x, y, z)`, our database column `Vector(768)` stores 768 numbers per chunk. | `EMBEDDING_DIM = 768` and `output_dimensionality=768`. |
| **Cosine Similarity / Distance** | Measuring how similar two vectors are by the **angle** between them (`1.0` = pointing the exact same direction; `0.0` = unrelated/perpendicular; `-1.0` = opposite). `cosine_distance = 1 - cosine_similarity`. | Used by `pgvector`'s `vector_cosine_ops` HNSW index in `document.py`. |
| **L2 Normalization (Unit Vector)** | Scaling a vector so its geometric arrow length equals exactly `1.0` (`sqrt(v0² + v1² + ... + v767²) == 1.0`), without changing the direction it points! | `_l2_normalize(vec)` helper applied to every output vector. |
| **Matryoshka Embeddings** | Named after Russian nesting dolls: modern models like `gemini-embedding-001` train their 3,072 numbers so the most important meaning lives in the **first 768 numbers**, letting us slice down to 768 dimensions with minimal quality loss and 4x smaller DB storage! | Enabled via `output_dimensionality=768` in `EmbedContentConfig`. |
| **Asymmetric `task_type`** | A hint telling the embedding model whether an input is a **long answer passage** (`RETRIEVAL_DOCUMENT`) or a **short search question** (`RETRIEVAL_QUERY`). | Default `"RETRIEVAL_DOCUMENT"` in `embed_texts()`, `"RETRIEVAL_QUERY"` in `embed_query()`. |
| **Feature Hashing (Hashing Trick)** | Turning words into fixed-size vector coordinates offline by hashing each word into a bucket `0..767` with a `±1` sign—no neural network or internet required! | Used inside our `local` provider mode. |

---

## 2. Real-Life Analogy & Mental Models

### Analogy 1: The 768-Dial "Meaning Equalizer" (What an Embedding Is)
Imagine trying to organize every item in a giant store using just **3 dials** from `-1.0` to `+1.0`:
- Dial 1: *Edible?*
- Dial 2: *Electronic?*
- Dial 3: *Cold-Weather Gear?*

Now look at the coordinates of three items:
- **NordDrive X400 Inverter:** `[-0.9, +0.95, +0.7]`
- **ArcticPump S2 Seal Heater:** `[-0.9, +0.85, +0.9]` *(Very close arrow direction!)*
- **Employee Cafeteria Lunch Policy:** `[+0.8, -0.8, -0.2]` *(Pointing in a totally different direction!)*

A neural embedding model like `gemini-embedding-001` does this exact same thing—except instead of 3 dials, it uses **768 subtle meaning dials** learned from billions of sentences! When PostgreSQL runs a vector search, it simply finds the chunks whose 768 dials point in the closest direction to the user's question.

### Analogy 2: Flight Simulator vs. Live Jet Engines (Provider Modes)
Modern airplanes have standardized cockpit controls (yoke, throttle, rudder pedals). Whether the cockpit is connected to **real jet engines in the sky** (`gemini` / `vertex` mode) or **a deterministic ground flight simulator** (`local` mode), the pilot (`ingest.py` and `retrieval.py`) pushes the **exact same controls** (`embed_texts()` and `embed_query()`) and gets back the **exact same instrument readings** (`list[float]` of 768 numbers)!
- You don't rewrite the cockpit when testing on the ground; you just flip one configuration switch (`EMBEDDING_PROVIDER=local` vs. `EMBEDDING_PROVIDER=gemini`).

### Real-Life -> Code Mapping

| In Real Life | In Our Codebase (`embeddings.py`) | Why They Work the Same Way |
| :--- | :--- | :--- |
| **Standardized Cockpit Controls** | `embed_texts(...)` & `embed_query(...)` | Callers never care *which* engine generated the 768 floats. |
| **Cockpit Mode Switch** | `settings.embedding_provider` in `config.py` | Selects `"local"`, `"gemini"`, or `"vertex"` purely via `.env`. |
| **Live Jet Engines (Cloud AI)** | `_embed_with_genai(...)` using `google-genai` | Deep semantic understanding across synonyms and phrasing. |
| **Deterministic Flight Simulator** | `_embed_local(...)` using signed feature hashing | Instant, zero-cost, offline-proof vectors that still match shared keywords/phrases in tests. |
| **Shipping 64 Boxes per Delivery Truck** | Batch slicing `texts[i : i + 64]` | Avoids exceeding cloud API batch limits while staying fast (1 network trip per 64 chunks instead of 64 separate trips!). |
| **Calibrating Every Compass Needle to Length 1 Inch** | `_l2_normalize(vector)` | Ensures every vector has unit length `1.0` so cosine similarity only compares *direction*, never text length. |

> [!CAUTION]
> **Critical Rule Where the Analogy Matters Most — Never Mix Engines Without Re-Ingesting!**  
> The 768 coordinates from `local` mode and the 768 coordinates from `gemini-embedding-001` are like **Imperial miles from London** vs. **Metric kilometers from Tokyo**—both are lists of numbers, but they live in **completely incompatible coordinate spaces**! Always use the **same** `EMBEDDING_PROVIDER` (and `EMBEDDING_MODEL`) when querying (`embed_query`) as you used when ingesting (`embed_texts`). If you switch `.env` from `local` to `gemini`, just re-run `ingest.py` (which is idempotent!) to re-embed all chunks in the new space.

---

## 3. Visual Architecture, Flowcharts & Concrete Data Trace

### 3.1 Big-Picture Dual Path: Ingestion Time vs. Search Time

```mermaid
flowchart TD
    subgraph Ingest["Path 1: Offline Ingestion (ingest.py)"]
        direction LR
        C["ChunkDraft.content (from chunking.py)"] --> ET["embed_texts(texts, task_type='RETRIEVAL_DOCUMENT')"]
        ET --> V1["list[list[float]] (N x 768 unit vectors)"]
        V1 --> PG[("PostgreSQL document_chunks.embedding Vector(768)")]
    end

    subgraph Search["Path 2: Live User Search (retrieval.py)"]
        direction LR
        Q["User Question: 'What causes ERR-402?'"] --> EQ["embed_query(text) -> task_type='RETRIEVAL_QUERY'"]
        EQ --> V2["list[float] (1 x 768 unit vector)"]
        V2 --> COS["pgvector Cosine Distance (<=>) + SQL RBAC"]
    end

    PG --> COS
```

---

### 3.2 Internal Execution & Provider Routing Flowchart (`embeddings.py`)

```mermaid
flowchart TD
    Start(["embed_texts(texts, task_type)"]) --> Empty{"Is texts == []?"}
    Empty -- "Yes" --> RetEmpty(["Return []"])
    Empty -- "No" --> ReadCfg["Read settings = get_settings()"]
    ReadCfg --> Mode{"settings.embedding_provider?"}

    Mode -- "'local'" --> LocalLoop["For each text: tokenize words + bigrams -> signed blake2b hash into 768 buckets -> _l2_normalize"]
    LocalLoop --> Validate

    Mode -- "'gemini' or 'vertex'" --> GetClient["Get cached genai.Client (_get_genai_client)"]
    GetClient --> BatchLoop["Slice texts into batches of 64"]
    BatchLoop --> CallAPI["client.models.embed_content(model=..., contents=batch, config=EmbedContentConfig(task_type=..., output_dimensionality=768))"]
    CallAPI --> NormCloud["Extract emb.values and apply _l2_normalize()"]
    NormCloud --> Validate

    Mode -- "Anything else" --> Err(["Raise ValueError (Unsupported provider)"])

    Validate{"Every vector len == 768?"}
    Validate -- "No" --> DimErr(["Raise ValueError (Dimension mismatch)"])
    Validate -- "Yes" --> Done(["Return list[list[float]]"])
```

---

### 3.3 Inside the `local` Deterministic Feature-Hashing Pipeline

How do we turn text into a meaningful 768-dim vector **offline** without downloading a 500 MB neural network?

```mermaid
flowchart LR
    T["Input Text: 'ERR-402 NordDrive X400'"] --> TOK["Lowercase Tokens + Bigrams: ['err-402', 'norddrive', 'x400', 'err-402_norddrive', ...]"]
    TOK --> HASH["hashlib.blake2b(feature, digest_size=8)"]
    HASH --> BUCKET["Bytes 0..3 -> index = int % 768 (e.g., slot #412)"]
    HASH --> SIGN["Byte 4 -> sign = +1.0 or -1.0"]
    BUCKET & SIGN --> ACC["vec[index] += weight * sign"]
    ACC --> NORM["_l2_normalize(vec) -> Length = 1.0"]
```

---

### 3.4 Concrete Data Trace (Watch Real Inputs Become 768-Dim Vectors!)

Let's trace what happens step-by-step when we embed a chunk from `engineering_incident_runbook.md` and compare it with two queries in **`local` mode** (and see the exact SDK payload in **`gemini` mode**):

```text
══════════════════════════════════════════════════════════════════════════════
STAGE 0 — Inputs Arriving at embeddings.py
══════════════════════════════════════════════════════════════════════════════
chunk_text = (
    "Document: NordicWorks Group — Engineering & Support Incident Runbook\n"
    "Section: 2. Standard Operating Procedure: ERR-402\n\n"
    "ERR-402 occurs when rapid deceleration of a NordDrive X400 pushes DC bus voltage above 820V."
)
query_matching   = "How do we troubleshoot ERR-402 on NordDrive X400?"
query_unrelated  = "How many paid vacation days do employees receive?"

   │
   ├──► IF EMBEDDING_PROVIDER="gemini":
   │      SDK Call:
   │        client.models.embed_content(
   │            model="gemini-embedding-001",
   │            contents=[chunk_text],
   │            config=types.EmbedContentConfig(
   │                task_type="RETRIEVAL_DOCUMENT",
   │                output_dimensionality=768,
   │            ),
   │        )
   │      Raw API vector (truncated from 3072 -> 768 dims):
   │        [-0.0184, 0.0412, ..., 0.0091]   (raw L2 norm ≈ 0.52 — NOT 1.0 yet!)
   │      After _l2_normalize():
   │        [-0.0353, 0.0792, ..., 0.0175]   (len = 768, L2 norm = 1.000000!)
   │
   └──► IF EMBEDDING_PROVIDER="local":
          Extracted features for chunk_text:
            unigrams: ["document", "nordicworks", ..., "err-402", "norddrive", "x400", "820v"]
            bigrams:  ["norddrive_x400", "dc_bus", "bus_voltage", ...]
          Signed bucket updates (768-float array):
            "err-402"        -> blake2b -> bucket #194 (+1.0)
            "norddrive"      -> blake2b -> bucket #603 (-1.0)
            "x400"           -> blake2b -> bucket #087 (+1.0)
            "norddrive_x400" -> blake2b -> bucket #519 (+1.5)  (bigram bonus!)
          After _l2_normalize():
            vec_chunk     = [0.0, ..., +0.182 (at #194), ..., -0.182 (at #603), ...] (len=768, norm=1.0)

══════════════════════════════════════════════════════════════════════════════
STAGE 2 — Cosine Similarity Check (Dot Product of Two Unit Vectors!)
══════════════════════════════════════════════════════════════════════════════
dot(vec_chunk, embed_query(query_matching))  ≈ +0.41  (HIGH match! Shared buckets #194, #603, #087, #519!)
dot(vec_chunk, embed_query(query_unrelated)) ≈ +0.01  (Near ZERO!Almost perpendicular in 768D space!)
```

Look at that result at the bottom: even with zero internet connection and zero GPU, your `local` fallback scores `+0.41` on the matching `ERR-402` question vs. `+0.01` on the vacation question!

---

## 4. Deep Dive: Core Programming Concepts Behind This Task

### Concept A: Matryoshka Embeddings (`output_dimensionality=768`) & Why We Must L2-Normalize!
By default, `gemini-embedding-001` produces **3,072 floats** per chunk. Why did our database schema in Milestone 1.3 pick `Vector(768)` instead of `Vector(3072)`?
1. **4x Smaller Storage & RAM:** HNSW vector indexes live in RAM for speed. 768 floats take 3 KB per chunk instead of 12 KB!
2. **4x Faster Distance Math:** Computing cosine distance across 768 numbers does 1/4th the CPU math on every SQL query.
3. **Matryoshka Training:** `gemini-embedding-001` was specially trained so its first 768 dimensions retain almost 99% of the retrieval accuracy of all 3,072 dimensions!

**Now here is a real-world catch straight from Google's official `gemini-embedding-001` documentation:**
- The full 3,072-dimensional vector returned by `gemini-embedding-001` has length `1.0` ($\sqrt{x_1^2 + x_2^2 + \dots + x_{3072}^2} = 1.0$).
- When you ask for `output_dimensionality=768`, the model slices the first 768 numbers. Because the remaining 2,304 numbers were chopped off, the length of those first 768 numbers is **less than `1.0`** (typically around `0.5`–`0.6`)!
- Google's documentation explicitly instructs developers: **when requesting `output_dimensionality` other than 3072 on `gemini-embedding-001`, normalize the returned vector to unit length!**

Writing `_l2_normalize` takes just 6 lines of pure Python `math`:
```python
import math


def _l2_normalize(vector: list[float]) -> list[float]:
    norm = math.sqrt(sum(x * x for x in vector))
    if norm == 0.0:
        return vector
    return [x / norm for x in vector]
```
Bonus superpower: once two vectors `a` and `b` are L2-normalized (`norm == 1.0`), their **cosine similarity** is literally just `sum(x * y for x, y in zip(a, b, strict=True))`!

---

### Concept B: Why Whole-String Hashing (`sha256(text)`) Fails Search, While Token Feature Hashing Succeeds
A very common trap when coding an offline embedding fallback is writing:
```python
# ❌ BAD FALLBACK — DO NOT DO THIS!
digest = hashlib.sha256(text.encode()).digest()
```
Why does hashing the *entire* string at once fail miserably for search tests?
Because cryptographic hashes like SHA-256 are designed with the **Avalanche Effect**: changing even **one single comma** (`"ERR-402"` vs. `"ERR-402?"`) flips ~50% of all output bits completely at random! In `pgvector`, `"ERR-402"` and `"What is ERR-402?"` would have `0.0` similarity—making it impossible to test retrieval!

Instead, **Signed Feature Hashing (The Hashing Trick)** hashes **each individual word/token** separately:
1. Extract lowercase alphanumeric/hyphenated tokens (`re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*", text.lower())`)—notice that regex keeps technical codes like `"err-402"` and `"sku-nd-x400-w"` together as single tokens AND also lets us emit their sub-parts!
2. Skip ultra-common English filler words ("stop words" like `"the"`, `"is"`, `"and"`, `"of"`, `"to"`) so two unrelated sentences don't match just because both contain the word `"the"` five times!
3. Hash each meaningful token (and consecutive word pair "bigram" like `"executive_severance"`) with `hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()`:
   - First 4 bytes -> `bucket = int.from_bytes(digest[:4], "little") % 768`
   - 5th byte -> `sign = 1.0 if (digest[4] & 1) == 0 else -1.0`
   - Add `sign` into `vector[bucket]`.
4. Call `_l2_normalize(vector)`!

What if someone passes `"   "` or `"???"` where zero tokens survive? If `norm == 0.0`, set `vector[0] = 1.0` (or hash the raw string into one bucket) so `pgvector` never receives an all-zeros vector (since cosine distance `0 / 0` on an all-zeros vector produces `NaN` in SQL!). **That tiny all-zeros guard saves hours of debugging PostgreSQL `NaN` sorting bugs!**

---

### Concept C: Official `google-genai` SDK Client Setup (`gemini` vs. `vertex`)
In our installed `google-genai>=3.6.1` SDK (`from google import genai` and `from google.genai import types`—**never** the deprecated legacy `google-generativeai` package!), the **exact same `genai.Client`** class handles both authentication modes:

```python
from google import genai

# Mode A: Gemini Developer API (uses GEMINI_API_KEY from Google AI Studio)
client = genai.Client(api_key=settings.gemini_api_key)

# Mode B: Google Cloud Vertex AI (uses Application Default Credentials + Project/Location)
client = genai.Client(
    vertexai=True,
    project=settings.gcp_project_id,
    location=settings.gcp_location,
)
```
And regardless of which way `client` was created, the embedding call is **100% identical**:
```python
response = client.models.embed_content(
    model=settings.embedding_model,  # e.g., "gemini-embedding-001"
    contents=batch_texts,            # list[str]
    config=types.EmbedContentConfig(
        task_type=task_type,         # "RETRIEVAL_DOCUMENT" or "RETRIEVAL_QUERY"
        output_dimensionality=768,
    ),
)
```
Each embedding vector comes back in `response.embeddings` (a list matching `batch_texts` 1-to-1), where `item.values` holds the `list[float]`!

---

## 5. Step-by-Step Guided Implementation

> [!IMPORTANT]
> **How to Use This Section:** Follow Steps 1 through 5 in order, typing the code yourself and running each **15-second Micro-Checkpoint** before moving to the next step!

---

### Step 1: Add Embedding Configuration to `config.py` and `.env.example`
- **Target Files:** `backend/app/core/config.py` and `.env.example`
- **Goal of This Step:** Let `Settings` load `EMBEDDING_PROVIDER`, `EMBEDDING_MODEL`, `GEMINI_API_KEY`, `GCP_PROJECT_ID`, and `GCP_LOCATION` cleanly with safe offline-first defaults so existing Milestone 1 tests continue passing with zero `.env` changes required.

#### How to Implement It
1. Open [config.py](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/backend/app/core/config.py) and add `from typing import Literal` at the top.
2. Inside `class Settings(BaseSettings):`, right below `environment: str = "development"`, add:
   ```python
   embedding_provider: Literal["local", "gemini", "vertex"] = "local"
   embedding_model: str = "gemini-embedding-001"
   gemini_api_key: str | None = None
   gcp_project_id: str | None = None
   gcp_location: str = "us-central1"
   ```
   *Why `Literal["local", "gemini", "vertex"] = "local"`?*
   - Pydantic automatically validates at startup that nobody accidentally typed `EMBEDDING_PROVIDER=gemni` (typo!) in `.env`!
   - Defaulting to `"local"` guarantees that `pytest` in CI or on a fresh machine without cloud keys works immediately out of the box.
3. Open [.env.example](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/.env.example) and add clear placeholders so teammates know the available knobs:
   ```env
   EMBEDDING_PROVIDER=local
   EMBEDDING_MODEL=gemini-embedding-001
   GEMINI_API_KEY=
   ```
   *(If you have a Gemini API key or Vertex project configured in your personal `.env`—which is gitignored—you can set `EMBEDDING_PROVIDER=gemini` and `GEMINI_API_KEY=...` there whenever you want live cloud embeddings!)*

#### Common Beginner Pitfalls ("If You See This Error...")
- **Pitfall 1 — Making `gemini_api_key: str` Required (No `= None` Default):** If you forget `| None = None`, every test running in `local` mode without a `GEMINI_API_KEY` will crash at startup with `pydantic_core.ValidationError: Field required`! Keep cloud keys optional at startup and validate them *lazily* only when `embedding_provider` is `"gemini"` or `"vertex"`.

#### Micro-Checkpoint (Test Step 1 Now!)
```bash
cd backend && uv run python -c "from app.core.config import get_settings; s = get_settings(); print(s.embedding_provider, s.embedding_model)"
```
*Expected output:* `local gemini-embedding-001` (or whatever `EMBEDDING_PROVIDER` you set in `.env`).

---

### Step 2: Create `embeddings.py` Constants & `_l2_normalize`
- **Target File:** `backend/app/services/embeddings.py`
- **Goal of This Step:** Set up constants (`EMBEDDING_DIM = 768`, `DEFAULT_BATCH_SIZE = 64`), imports, and the mathematical `_l2_normalize` helper with an all-zero safety guard.

#### Building Blocks & Imports
- `import hashlib`, `import math`, `import re` — Standard library hashing, square root, and token regex.
- `from functools import lru_cache` — Caches the `genai.Client` connection pool so we don't recreate HTTP clients on every query.
- `from google import genai` and `from google.genai import types` — Official Google GenAI SDK (`google-genai`).
- `from app.core.config import get_settings` — Accesses your validated `.env` settings.

#### How to Implement It
1. Define module constants at the top of `backend/app/services/embeddings.py`:
   ```python
   EMBEDDING_DIM = 768
   _CLOUD_BATCH_SIZE = 64
   ```
2. Implement `_l2_normalize(vector: list[float]) -> list[float]`:
   - Compute `norm = math.sqrt(sum(val * val for val in vector))`.
   - **Zero-vector safety guard:** If `norm == 0.0`, return `[1.0, *([0.0] * (len(vector) - 1))]` (if `vector` is non-empty) so PostgreSQL `cosine_distance` never divides by zero (`NaN`)!
   - Otherwise return `[val / norm for val in vector]`.

#### Micro-Checkpoint (Test Step 2 Now!)
```bash
cd backend && uv run python -c "
import math
from app.services.embeddings import _l2_normalize
v = _l2_normalize([3.0, 4.0] + [0.0] * 766)
print('len:', len(v), 'first two:', v[:2], 'norm:', round(math.sqrt(sum(x*x for x in v)), 6))
"
```
*Expected output:* `len: 768 first two: [0.6, 0.8] norm: 1.0` (Remember the 3-4-5 right triangle from geometry: $3/5 = 0.6$, $4/5 = 0.8$, $0.6^2 + 0.8^2 = 1.0$!).

---

### Step 3: Implement the Deterministic `local` Feature-Hashing Embedder
- **Target File:** `backend/app/services/embeddings.py`
- **Goal of This Step:** Write `_embed_local_one(text: str) -> list[float]` so offline mode generates deterministic 768-dimensional unit vectors where texts sharing domain terms (`ERR-402`, `executive severance`, `ArcticPlatinum`) point in genuinely similar directions.

#### How to Implement It
1. Define a token regex and a compact stop-word set at module level:
   ```python
   _TOKEN_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
   _STOP_WORDS = frozenset({
       "a", "an", "and", "are", "as", "at", "be", "by", "do", "for", "from",
       "how", "in", "is", "it", "of", "on", "or", "that", "the", "this", "to",
       "was", "what", "when", "where", "which", "who", "why", "with",
   })
   ```
2. Write a small helper `_hash_accumulate(vec: list[float], feature: str, weight: float = 1.0) -> None`:
   - Compute an 8-byte digest: `digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()`.
   - Pick the bucket `0..767`: `idx = int.from_bytes(digest[:4], "little") % EMBEDDING_DIM`.
   - Pick the sign `+1.0` or `-1.0`: `sign = 1.0 if (digest[4] & 1) == 0 else -1.0`.
   - Update `vec[idx] += weight * sign`.
3. Write `_embed_local_one(text: str) -> list[float]`:
   - Start with `vec = [0.0] * EMBEDDING_DIM`.
   - Extract filtered tokens:
     ```python
     raw_tokens = _TOKEN_RE.findall(text.lower())
     tokens = [t for t in raw_tokens if t not in _STOP_WORDS]
     ```
   - If `not tokens` (e.g., input was only stop words or symbols like `"???"`), call `_hash_accumulate(vec, text.strip() or "__empty__", 1.0)` so even unusual strings map deterministically!
   - Otherwise:
     - For each `tok` in `tokens`:
       - Call `_hash_accumulate(vec, tok, weight=1.0)`.
       - If `"-" in tok` (like `"sku-nd-x400-w"` or `"err-402"`), *also* accumulate each hyphen sub-part (`for part in tok.split("-"): _hash_accumulate(vec, part, weight=0.5)`) so searching `"X400"` matches `"SKU-ND-X400-W"`!
     - For each adjacent pair of tokens (`for i in range(len(tokens) - 1):`), accumulate the bigram `f"{tokens[i]}_{tokens[i + 1]}"` with `weight=1.2` so multi-word phrases like `"executive severance"` or `"margin floor"` carry extra signal!
   - Return `_l2_normalize(vec)`.

#### Common Beginner Pitfalls ("If You See This Error...")
- **Pitfall 1 — Using Python's Built-in `hash(token)` Instead of `hashlib.blake2b`:**
  **HUGE PYTHON GOTCHA!** Python randomizes built-in `hash("hello")` every time a new Python process starts (a security feature called `PYTHONHASHSEED`)! If you used `hash(tok) % 768`, ingesting in one command and querying in a second command would produce **completely different vectors**! `hashlib.blake2b` is a cryptographic hash that is **100% identical across every OS, machine, and Python restart**.

#### Micro-Checkpoint (Test Step 3 Now!)
Verify determinism AND real similarity separation right in your terminal:
```bash
cd backend && uv run python -c "
from app.services.embeddings import _embed_local_one

v_doc = _embed_local_one('ERR-402 NordDrive X400 DC bus over-voltage firmware rollback')
v_q1  = _embed_local_one('How to fix ERR-402 on NordDrive X400?')
v_q2  = _embed_local_one('Annual paid vacation leave days and wellness subsidy')

sim_match = sum(a * b for a, b in zip(v_doc, v_q1, strict=True))
sim_other = sum(a * b for a, b in zip(v_doc, v_q2, strict=True))
assert v_doc == _embed_local_one('ERR-402 NordDrive X400 DC bus over-voltage firmware rollback')
print(f'Dim={len(v_doc)} | Matching query sim={sim_match:.3f} | Unrelated query sim={sim_other:.3f}')
"
```
*Expected output:* `Dim=768`, `Matching query sim` significantly positive (around `0.35`–`0.55`), and `Unrelated query sim` near `0.00`!

---

### Step 4: Implement Cloud Client Factory & Batched `google-genai` Embedding
- **Target File:** `backend/app/services/embeddings.py`
- **Goal of This Step:** Support `EMBEDDING_PROVIDER=gemini` and `EMBEDDING_PROVIDER=vertex` using the official `google-genai` SDK with client caching, batching, dimension checking, and L2 normalization.

#### How to Implement It
1. Write a cached client factory keyed by explicit arguments (so tests can also clear or vary settings cleanly):
   ```python
   @lru_cache(maxsize=4)
   def _get_genai_client(
       provider: str,
       api_key: str | None,
       project: str | None,
       location: str,
   ) -> genai.Client:
       if provider == "gemini":
           if not api_key:
               raise ValueError(
                   "EMBEDDING_PROVIDER='gemini' requires GEMINI_API_KEY to be set in .env"
               )
           return genai.Client(api_key=api_key)

       if provider == "vertex":
           if not project:
               raise ValueError(
                   "EMBEDDING_PROVIDER='vertex' requires GCP_PROJECT_ID to be set in .env"
               )
           return genai.Client(vertexai=True, project=project, location=location)

       raise ValueError(f"Unsupported cloud embedding provider: {provider!r}")
   ```
2. Write `_embed_cloud_texts(texts: list[str], task_type: str) -> list[list[float]]`:
   - Load `settings = get_settings()`.
   - Obtain `client = _get_genai_client(settings.embedding_provider, settings.gemini_api_key, settings.gcp_project_id, settings.gcp_location)`.
   - Initialize `all_vectors: list[list[float]] = []`.
   - Loop in batches: `for start in range(0, len(texts), _CLOUD_BATCH_SIZE):`
     - `batch = texts[start : start + _CLOUD_BATCH_SIZE]`
     - Call `client.models.embed_content(...)`:
       ```python
       response = client.models.embed_content(
           model=settings.embedding_model,
           contents=batch,
           config=types.EmbedContentConfig(
               task_type=task_type,
               output_dimensionality=EMBEDDING_DIM,
           ),
       )
       ```
     - Verify `response.embeddings` exists and has `len(response.embeddings) == len(batch)`.
     - For each `emb` in `response.embeddings`:
       - Verify `emb.values` is not `None` and `len(emb.values) == EMBEDDING_DIM` (raise a clear `ValueError` if not).
       - Append `_l2_normalize(list(emb.values))` to `all_vectors`.
   - Return `all_vectors`.

#### Common Beginner Pitfalls ("If You See This Error...")
- **Pitfall 1 — Importing Legacy `google.generativeai`:** Never write `import google.generativeai`—that old SDK is deprecated and not even installed. Always write `from google import genai` and `from google.genai import types`.
- **Pitfall 2 — Passing `contents=texts` Without Batching:** If a future document produces 300 chunks, a single unbatched `embed_content` call will fail with HTTP `400 INVALID_ARGUMENT: At most 100/250 requests can be in one batch`. Slicing by `_CLOUD_BATCH_SIZE = 64` handles any list size automatically!
- **Pitfall 3 — Returning `emb.values` Without `_l2_normalize`:** Remember Google's `gemini-embedding-001` docs: truncated 768-dim slices are *not* unit-normalized by the server, so calling `_l2_normalize(list(emb.values))` keeps your cloud vectors properly normalized!

#### Micro-Checkpoint (Test Step 4 Error Guard Now!)
Verify that missing cloud credentials produce your clean, helpful `ValueError` instead of a cryptic SDK traceback:
```bash
cd backend && uv run python -c "
from app.services.embeddings import _get_genai_client
try:
    _get_genai_client('gemini', None, None, 'us-central1')
except ValueError as exc:
    print('Caught expected guard:', exc)
"
```
*Expected output:* `Caught expected guard: EMBEDDING_PROVIDER='gemini' requires GEMINI_API_KEY to be set in .env`

---

### Step 5: Expose Public `embed_texts(...)` and `embed_query(...)`
- **Target File:** `backend/app/services/embeddings.py`
- **Goal of This Step:** Build the clean, exact public API contract requested in the task specification.

#### Exact Public Signatures & Logic
1. **`embed_texts(texts: list[str], task_type: str = "RETRIEVAL_DOCUMENT") -> list[list[float]]`:**
   - If `not texts`, return `[]` immediately (zero API calls!).
   - Read `provider = get_settings().embedding_provider.lower()`.
   - If `provider == "local"`:
     - Return `[_embed_local_one(text) for text in texts]`.
   - If `provider in ("gemini", "vertex")`:
     - Return `_embed_cloud_texts(texts, task_type=task_type)`.
   - Otherwise raise `ValueError(f"Unsupported EMBEDDING_PROVIDER: {provider!r}")`.

2. **`embed_query(text: str) -> list[float]`:**
   - Guard against blank queries:
     ```python
     if not text or not text.strip():
         raise ValueError("Query text must not be empty.")
     ```
   - Delegate cleanly to `embed_texts`:
     ```python
     return embed_texts([text], task_type="RETRIEVAL_QUERY")[0]
     ```

#### Micro-Checkpoint (Test Step 5 End-to-End With Your Chunker!)
Chain your own `chunking.py` directly into your new `embeddings.py` on the real Engineering Runbook!
```bash
cd backend && uv run python -c "
from pathlib import Path
from app.services.chunking import chunk_markdown
from app.services.embeddings import EMBEDDING_DIM, embed_query, embed_texts

md = Path('../data/documents/engineering_incident_runbook.md').read_text(encoding='utf-8')
chunks = chunk_markdown(md, 'NordicWorks Group — Engineering & Support Incident Runbook')
doc_vecs = embed_texts([c.content for c in chunks])
q_vec = embed_query('How do I roll back NordOS firmware for ERR-402?')

assert len(doc_vecs) == len(chunks)
assert all(len(v) == EMBEDDING_DIM for v in doc_vecs)
assert len(q_vec) == EMBEDDING_DIM

# Score every chunk by cosine similarity (dot product since vectors are L2-normalized!)
scored = sorted(
    zip((sum(a * b for a, b in zip(q_vec, dv, strict=True)) for dv in doc_vecs), chunks, strict=True),
    key=lambda pair: pair[0],
    reverse=True,
)
print('Top matched chunk section:', scored[0][1].section_title, f'(score={scored[0][0]:.3f})')
"
```
*Expected output:* All assertions pass (`768` dims everywhere!), and the top-ranked section from `engineering_incident_runbook.md` is right in the **`ERR-402` / `Firmware Rollback Procedure`** sections! Think about that: you just ran an in-memory mini vector search across a real NordicWorks document!

---

### Final End-to-End Verification Checklist
Run these checks from `backend/` to be 100% sure everything is rock-solid:
- [ ] **Linter passes cleanly:** `uv run ruff check .`
- [ ] **Milestone 1 tests still pass:** `uv run pytest -v`
- [ ] **Empty batch edge case:** `embed_texts([])` returns `[]` without error.
- [ ] **Blank query edge case:** `embed_query("   ")` raises `ValueError`.
- [ ] **Dimension & unit-norm invariant:** Both `embed_texts(["test"])[0]` and `embed_query("test")` have `len == 768` and `abs(math.sqrt(sum(x*x for x in v)) - 1.0) < 1e-6`.
- [ ] *(Optional if you have a `GEMINI_API_KEY`)* Temporarily run with `EMBEDDING_PROVIDER=gemini` and confirm `embed_query("NordDrive X400")` returns a 768-float vector from `gemini-embedding-001`!

---

## 6. Check Your Understanding (Questions for You!)

Write your answers directly inside the `> ` quote blocks below in your own words—short bullet points or conversational explanations are great! Try thinking through each one before opening any hint, and let me know when you'd like me to review them!

---

### Part A: Core Concepts (In Your Own Words)

#### Q1. What Is a 768-Dimensional Embedding?
If a non-AI developer friend asks you: *"Why are we storing an array of 768 floats next to every paragraph in Postgres—what do those 768 numbers actually represent, and what problem do they solve that `LIKE '%keyword%'` cannot?"*, how would you explain it?

<details>
<summary>💡 Need a hint? (Click to expand after trying on your own)</summary>

Think about what happens when a user searches *"recover from voltage spike"* while the document says *"ERR-402 Over-Voltage Rollback"*, and remember the "meaning coordinates / sliders" mental model.
</details>

**Your answer:**
> 

---

#### Q2. Why `RETRIEVAL_DOCUMENT` vs. `RETRIEVAL_QUERY`?
Why does `embed_texts` default to `task_type="RETRIEVAL_DOCUMENT"` while `embed_query` passes `task_type="RETRIEVAL_QUERY"` instead of using the exact same `task_type` for both?

<details>
<summary>💡 Need a hint? (Click to expand after trying on your own)</summary>

Compare the shape and style of what a user types into a search bar (a short 6-word question) vs. what lives in `document_chunks` (a 300-token policy explanation or table). What are we asking the neural network to optimize for?
</details>

**Your answer:**
> 

---

#### Q3. Matryoshka Truncation & L2 Normalization
`gemini-embedding-001` natively generates 3,072-dimensional vectors, yet we pass `output_dimensionality=768` and then run `_l2_normalize()`.
1. Why did we pick 768 dimensions instead of 3,072?
2. Why did we need to run `_l2_normalize()` after receiving the 768-dim vector?

<details>
<summary>💡 Need a hint? (Click to expand after trying on your own)</summary>

Think about storage/HNSW index memory in Postgres (`Vector(768)`), and what happens to the geometric length ($\sqrt{\sum x_i^2}$) of a unit vector when you chop off its last 2,304 numbers!
</details>

**Your answer:**
> 

---

### Part B: Debugging & "What Would Happen If..."

#### Q4. The Python Built-In `hash()` Trap!
Suppose in `_embed_local_one`, instead of `hashlib.blake2b(feature.encode())`, you wrote `idx = hash(feature) % 768`. Everything passes when you run `ingest` and `search` inside the *same* Python test script—but the moment you run `uv run python -m app.services.ingest` in Terminal 1 and then start `uvicorn` in Terminal 2 to search, **none of your queries match the ingested chunks anymore!** Why?

<details>
<summary>💡 Need a hint? (Click to expand after trying on your own)</summary>

Remember `PYTHONHASHSEED`! What does Python do to built-in `hash("some_string")` every time a brand-new Python interpreter process starts up?
</details>

**Your answer:**
> 

---

#### Q5. The Mixed-Provider Bug (`local` Ingest + `gemini` Search)
Suppose you run the ingestion pipeline on Monday with `EMBEDDING_PROVIDER=local` (populating `document_chunks` with 60 vectors). On Tuesday, you change `.env` to `EMBEDDING_PROVIDER=gemini` with a real API key, start FastAPI **without** re-running ingestion, and test search.
1. Will PostgreSQL throw a SQL error when comparing the vectors?
2. What will happen to the search results, and why?

<details>
<summary>💡 Need a hint? (Click to expand after trying on your own)</summary>

Both vectors have `len == 768`, so check whether Postgres `Vector(768)` cares *how* those 768 floats were created—and then think about whether bucket `#194` in `blake2b` hashing means the same thing as dimension `#194` in `gemini-embedding-001`!
</details>

**Your answer:**
> 

---

#### Q6. The All-Zeros Vector Edge Case
In `_l2_normalize`, why did we check `if norm == 0.0:` and guard against returning `[0.0, 0.0, ..., 0.0]`? What math operation fails both in Python (`x / norm`) and inside PostgreSQL's `cosine_distance` (`1 - (A · B) / (||A|| * ||B||)`) if an all-zeros vector sneaks through?

<details>
<summary>💡 Need a hint? (Click to expand after trying on your own)</summary>

Plug `norm = 0.0` into `val / norm` in Python (`ZeroDivisionError`!) and into the denominator `||A|| * ||B||` of cosine similarity in SQL (`0 / 0 = NaN`!).
</details>

**Your answer:**
> 

---

### Part C: Engineering Tradeoffs & Interview Readiness

#### Q7. Why Token Feature Hashing Beats `SHA-256(whole_string)` for Offline Testing
In an interview, you mention you built a deterministic local embedding fallback so CI runs without cloud API keys. The interviewer asks: *"Neat! How did you generate the local vectors? Did you just hash the whole paragraph string with SHA-256?"* Explain why hashing the *whole string* at once fails retrieval tests, whereas **per-token signed feature hashing** works!

<details>
<summary>💡 Need a hint? (Click to expand after trying on your own)</summary>

Contrast the **cryptographic avalanche effect** on whole strings (`"ERR-402"` vs `"Fix ERR-402"`) with hashing individual words into shared bucket indices `0..767` with `±1` signs.
</details>

**Your answer:**
> 

---

#### Q8. Why Batch Cloud Embedding Calls (`_CLOUD_BATCH_SIZE = 64`)?
Compare three ways to embed 320 chunks in `_embed_cloud_texts`:
- **Way A:** Loop `for text in texts:` making 320 separate HTTP calls of 1 text each.
- **Way B:** Send all 320 texts in 1 single giant HTTP call (`contents=texts`).
- **Way C:** Slice into batches of 64 (5 HTTP calls of 64 texts each).

What goes wrong with Way A, and what goes wrong with Way B?

<details>
<summary>💡 Need a hint? (Click to expand after trying on your own)</summary>

For Way A, think about network round-trip latency (~150–300 ms per HTTPS call × 320 calls!) and rate limits. For Way B, think about cloud API per-request batch size caps (e.g. max 100/250 items or payload size limits).
</details>

**Your answer:**
> 

---

#### Q9. Lazy Credential Validation vs. Startup Validation
In Step 1 (`config.py`), we made `database_url: str` and `jwt_secret_key: str` **required at startup**, whereas we made `gemini_api_key: str | None = None` **optional at startup** and only raised `ValueError` inside `_get_genai_client` when `EMBEDDING_PROVIDER="gemini"`. Why is that difference intentional?

<details>
<summary>💡 Need a hint? (Click to expand after trying on your own)</summary>

Every run of the backend needs a database and JWT signing, regardless of mode—whereas a developer or CI runner using `EMBEDDING_PROVIDER=local` or `EMBEDDING_PROVIDER=vertex` legitimately has no `GEMINI_API_KEY`!
</details>

**Your answer:**
> 

---

## 7. Reference Shelf & Quick-Lookup Cheat Sheet

### 7.1 `google-genai` & Vector Math Quick-Syntax Cheat Sheet

| Task / Operation | Current Python 3.13 / `google-genai` Pattern | Notes / Gotchas |
| :--- | :--- | :--- |
| **Create Gemini API Client** | `from google import genai`<br>`client = genai.Client(api_key=key)` | Never use deprecated `google.generativeai`. |
| **Create Vertex AI Client** | `client = genai.Client(vertexai=True, project=proj, location=loc)` | Uses Google Cloud ADC (`gcloud auth application-default login` or service account). |
| **Embed a batch of texts (768-dim)** | `from google.genai import types`<br>`res = client.models.embed_content(`<br>`    model="gemini-embedding-001",`<br>`    contents=batch_list,`<br>`    config=types.EmbedContentConfig(`<br>`        task_type="RETRIEVAL_DOCUMENT",`<br>`        output_dimensionality=768,`<br>`    ),`<br>`)`<br>`vecs = [list(e.values) for e in res.embeddings]` | Always L2-normalize `gemini-embedding-001` outputs when `output_dimensionality < 3072`! |
| **L2-normalize a vector** | `norm = math.sqrt(sum(x * x for x in v))`<br>`unit_v = [x / norm for x in v]` | Guard `if norm == 0.0` first to avoid `ZeroDivisionError` and SQL `NaN`. |
| **Cosine similarity of two unit vectors** | `sim = sum(a * b for a, b in zip(u, v, strict=True))` | Valid shortcut whenever both `u` and `v` already have L2 norm `1.0`! |
| **Deterministic cross-process hash** | `d = hashlib.blake2b(s.encode("utf-8"), digest_size=8).digest()`<br>`bucket = int.from_bytes(d[:4], "little") % 768` | Fast, stdlib-only, and immune to `PYTHONHASHSEED` randomization. |
| **Batch a list into chunks of size $B$** | `for i in range(0, len(items), B):`<br>`    batch = items[i : i + B]` | Cleanest Python idiom; final slice automatically shrinks to remaining items. |

---

### 7.2 Connected Files in This Repository
- [01-chunking-and-ingestion-pipeline.md](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/docs/milestones/2/01-chunking-and-ingestion-pipeline.md) — Milestone 2.1 roadmap showing how `chunking.py` (Step 2) + `embeddings.py` (Step 3) come together in `ingest.py` (Step 4).
- [chunking.py](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/backend/app/services/chunking.py) — Your Markdown-aware chunker whose `ChunkDraft.content` strings feed directly into `embed_texts()`.
- [config.py](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/backend/app/core/config.py) — Centralized `Settings` class (`pydantic-settings`) where you'll add the `embedding_*` fields.
- [.env.example](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/.env.example) — Template of environment variables tracked in Git.
- [document.py](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/backend/app/models/document.py#L75-L89) — Defines `DocumentChunks.embedding` as `Vector(768)` with `ix_document_chunks_embedding` (`hnsw`, `vector_cosine_ops`).
- [02-rbac-sql-vector-and-fts-search.md](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/docs/milestones/2/02-rbac-sql-vector-and-fts-search.md) — Shows how `embed_query()` feeds `DocumentChunks.embedding.cosine_distance(query_embedding)` in Milestone 2.2.

---

### 7.3 Official Documentation & Further Reading
- **[Google Gemini API — Embeddings Guide (`gemini-embedding-001`)](https://ai.google.dev/gemini-api/docs/embeddings)** — *Best for:* Official documentation on `client.models.embed_content`, `task_type` options (`RETRIEVAL_DOCUMENT`, `RETRIEVAL_QUERY`, `SEMANTIC_SIMILARITY`), `output_dimensionality`, and L2 normalization for smaller dimensions.
- **[Google GenAI Python SDK (`googleapis/python-genai`)](https://googleapis.github.io/python-genai/)** — *Best for:* Exact reference on `genai.Client(...)` for both Gemini Developer API (`api_key=...`) and Vertex AI (`vertexai=True, project=..., location=...`).
- **[Matryoshka Representation Learning (Kusupati et al.)](https://arxiv.org/abs/2205.13147)** — *Best for:* Understanding the clever nested training trick that allows slicing a 3,072-dim embedding down to 768 dims without retraining the model.
- **[Feature Hashing for Large Scale Multitask Learning (Weinberger et al.)](https://arxiv.org/abs/0902.2206)** — *Best for:* The classic paper explaining why adding a random `±1` sign bit during feature hashing cancels out hash collisions mathematically!
- **[pgvector Documentation — Querying & Cosine Distance (`<=>`)](https://github.com/pgvector/pgvector#querying)** — *Best for:* Seeing how PostgreSQL stores `vector(768)` columns and indexes them with HNSW (`vector_cosine_ops`).
- **[Python `hashlib.blake2b` Standard Library Docs](https://docs.python.org/3/library/hashlib.html#blake2)** — *Best for:* Fast, configurable-length deterministic hashing built right into Python's standard library.
