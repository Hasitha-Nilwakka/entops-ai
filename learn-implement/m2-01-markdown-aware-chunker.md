# Learn & Implement: Markdown-Aware Document Chunker (`chunking.py`)

> **Task Source:** [01-chunking-and-ingestion-pipeline.md](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/docs/milestones/2/01-chunking-and-ingestion-pipeline.md) (Milestone 2.1 — Step 2, GitHub Issue #7)  
> **Estimated Study + Build Time:** ~75 minutes (~25 min reading & tracing, ~50 min coding & testing)  
> **Prerequisites:** Milestone 1 completed (Python basics, functions, loops, lists, strings, and our `Documents` / `DocumentChunks` SQLAlchemy models)  
> **Files You Will Touch:**
> - `backend/app/services/chunking.py` *(create — pure Python module that splits Markdown documents into context-rich `ChunkDraft` objects)*

### What You Will Master in This Guide
- **Structure-Aware Chunking:** Why splitting documents by Markdown headings (`##` / `###`) and paragraphs (`\n\n`) keeps tables, numbered runbooks, and policy rules intact instead of slicing them in half.
- **Tokens vs. Characters:** How Large Language Models (LLMs) and embedding models measure text in **tokens**, why `450 tokens ≈ 1,800 characters`, and how to count tokens reliably using `tiktoken` with an offline fallback.
- **Sliding-Window Overlap:** How to split oversized sections across multiple chunks while carrying ~60 tokens of trailing context forward—without accidentally writing an infinite loop.
- **Contextual Prepending (Solving "Orphaned Chunks"):** Why stamping the document title and section breadcrumb onto every chunk dramatically improves both vector similarity search and PostgreSQL full-text search.
- **Clean Typed Contracts in Python 3.13:** Designing immutable `@dataclass` objects (`ChunkDraft`) that pass `ruff` strict lint checks and map cleanly onto our `DocumentChunks` database table.

---

## 1. What Is This Task Really About? (Plain-English Breakdown)

### The Big Picture
In Milestone 1, we created five internal NordicWorks policy documents inside [data/documents/](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/data/documents/) (like the Employee Handbook, Sales Pricing Playbook, and Engineering Incident Runbook) and saved their metadata rows in the `documents` table. However, the `document_chunks` table in PostgreSQL is still **completely empty**!

Later in EnterpriseOps-AI, when an employee asks the AI assistant a question like:
> *"What is the maximum hotel nightly rate in Oslo, and when do I need pre-approval?"*

we do **not** paste all 5 entire company manuals into the AI prompt on every question (that would waste money, add latency, dilute accuracy, and risk leaking restricted documents). Instead, we use **RAG (Retrieval-Augmented Generation)**: we search our database for just the **3 to 5 most relevant paragraphs ("chunks")** the user is allowed to see, and hand *only* those snippets to the AI so it can answer accurately with citations.

Your job in `backend/app/services/chunking.py` is to build the **intelligent slicer** that reads a raw Markdown file and turns it into clean, bite-sized, self-explanatory `ChunkDraft` pieces ready to be embedded and stored in PostgreSQL.

### Why Do We Need a *Markdown-Aware* Chunker? (What Goes Wrong Without It)
A beginner's first instinct is usually: *"Why not just slice the string every 1,800 characters: `text[0:1800]`, `text[1800:3600]`?"*

Let's look at three disasters that happen on our **actual** NordicWorks documents if you slice blindly by character count:

1. **Disaster 1 — Sawing a Table in Half:**
   In [sales_pricing_playbook.md](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/data/documents/sales_pricing_playbook.md#L18-L24), there is a 7-column hardware pricing table. If character `1,800` lands on row 4 (`ArcticPump S2`), rows 1–3 go into Chunk 0 (with the column headers `Unit List Price | Unit COGS | Min. Gross Margin Floor`), while rows 4–5 land in Chunk 1 **with no column headers at all**—just mystery numbers like `| 22,800 EUR | 12,540 EUR | 45.0% | 34.0% |`! Neither a human nor an AI can tell which percentage is target margin vs. margin floor.
2. **Disaster 2 — "Orphaned" Chunks That Lost Their Topic:**
   In [hr_compensation_policy.md](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/data/documents/hr_compensation_policy.md#L106-L108), a bullet says: *"6 months contractual notice period, PLUS a lump-sum severance payment equal to 12 months of base salary."* If that bullet gets separated from its heading (`### 5.2 Executive Severance Terms — L7 C-Suite`), someone searching for *"Junior L1 technician notice period"* might accidentally match it, or someone searching for *"CEO severance"* might miss it because the word *"Executive"* only appeared in the heading above!
3. **Disaster 3 — Cutting a Thought Mid-Sentence:**
   If Chunk 0 ends with *"Never execute a firmware rollback while..."* and Chunk 1 starts with *"...the drive motor shaft is rotating (`rpm > 0`)."*, neither chunk holds the complete safety rule!

A **Markdown-aware chunker** prevents all three disasters by respecting the author's own structure (`##` / `###` headings and `\n\n` paragraphs), overlapping splits slightly, and stamping the document + section title onto every single chunk.

### Inputs -> Processing -> Outputs
- **Inputs:**
  1. `markdown_text: str` — The raw text read from a `.md` file (e.g., `data/documents/company_handbook.md`).
  2. `document_title: str` — The human-readable document title from [manifest.json](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/data/documents/manifest.json) (e.g., `"NordicWorks Group — Employee Company Handbook"`).
  3. Optional tuning knobs with sensible defaults: `max_tokens: int = 450` and `overlap_tokens: int = 60`.
- **What Happens Inside:**
  1. Walk the Markdown lines (ignoring `#` inside fenced ```` ``` ```` code blocks) to group content by `## ` and `### ` sections while keeping track of parent headings.
  2. Skip empty heading-only blocks (like `## 2. Working Hours...` when it is immediately followed by `### 2.1 Standard Schedule...` with no text in between).
  3. Prepend the context header (`Document: <title>\nSection: <heading>\n\n`) so every chunk stands on its own.
  4. If a section fits within `~450 tokens`, keep it whole as a single chunk. If it exceeds `~450 tokens`, split it along paragraph boundaries (`\n\n`) while carrying ~60 tokens of trailing text into the start of the next sub-chunk.
  5. Measure the token count of each finished chunk and assign sequential `chunk_index` numbers (`0, 1, 2, ...`).
- **Output:**
  - `list[ChunkDraft]` — An ordered list of typed `ChunkDraft(chunk_index, page_number, section_title, content, tokens_count)` objects.

### How It Plugs Into Our Existing Codebase
Open [document.py](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/backend/app/models/document.py#L61-L80) and compare `DocumentChunks` with `ChunkDraft`:

| `ChunkDraft` Field (in `chunking.py`) | `DocumentChunks` Column (in `document.py`) | How They Connect |
| :--- | :--- | :--- |
| `chunk_index: int` | `chunk_index: Mapped[int]` | Exact `0, 1, 2, ...` position of the chunk inside its parent document. |
| `page_number: int \| None` | `page_number: Mapped[int \| None]` | Set to `None` for `.md` files (Markdown has no physical pages; nullable column is ready if PDFs are added later). |
| `section_title: str` | *(Embedded inside `content`)* | Kept as a clean field on `ChunkDraft` for debugging/tests **and** prepended into `content` so SQL FTS and embeddings index it! |
| `content: str` | `content: Mapped[str]` | The context-prepended Markdown text stored in Postgres, turned into `content_tsv` (`TSVECTOR`) and embedded into `Vector(768)`. |
| `tokens_count: int` | `tokens_count: Mapped[int]` | Exact token count of `content` (helps monitor chunk sizing and LLM context budgets). |

Also check [pyproject.toml](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/backend/pyproject.toml#L22-L24): `tiktoken>=0.14.0` is **already installed** in your backend dependencies!

### Jargon Buster (New Terms Translated to Plain English)

| Term | Plain-English Meaning | Where You'll See It in This Task |
| :--- | :--- | :--- |
| **Chunk / Chunking** | Breaking a long document into smaller, meaningful passages (usually 150–450 tokens each) so a search engine can retrieve exact answers instead of whole books. | The entire purpose of `chunking.py`. |
| **Token** | The basic unit of text an AI model reads—roughly **3/4 of an English word** or **~4 characters**. Common words like `"policy"` are 1 token; complex codes like `"SKU-ND-X400-W"` split into multiple sub-word tokens. | `max_tokens = 450` (~1,800 chars), `overlap_tokens = 60`, and `ChunkDraft.tokens_count`. |
| **Tokenizer (`tiktoken`)** | A fast library that chops a string into the exact numeric token IDs an LLM uses, letting us count *real* tokens (`len(encoding.encode(text))`) instead of guessing with `.split()`. | Used inside your `count_tokens()` helper. |
| **Chunk Overlap** | Repeating a small tail (e.g., ~60 tokens) from the end of Chunk $N$ at the beginning of Chunk $N+1$ when splitting a long section, so ideas spanning the cut boundary aren't severed. | Used when a section exceeds `max_tokens`. |
| **Context Prepending** | Adding a short header (`Document: ...\nSection: ...`) to the top of every chunk's text before saving/embedding it, so an isolated chunk never loses track of *which* document and section it came from. | Applied when building `ChunkDraft.content`. |
| **Breadcrumb Heading** | Combining a parent `##` heading with its child `###` subheading (e.g., `"2. Working Hours > 2.1 Standard Schedule"`) just like a website navigation trail. | Stored in `section_title` and prepended to `content`. |
| **Fenced Code Block** | Lines wrapped between triple backticks (```` ```bash ... ``` ````) in Markdown. Inside a code block, `#` means a shell/Python comment—**not** a Markdown heading! | Tracked with a boolean `in_code_fence` while scanning lines. |
| **Dataclass (`@dataclass`)** | A built-in Python decorator that automatically generates `__init__`, `__repr__`, and `__eq__` for a class that mainly holds structured data fields—safer and cleaner than passing raw dictionaries around. | Used to define `ChunkDraft`. |

---

## 2. Real-Life Analogy & Mental Model

### Imagine: Turning Reference Manuals into Smart Study Index Cards
Imagine your company hands you 5 thick binders (HR Policy, Sales Pricing, Engineering Runbook, Handbook, Board Strategy) and asks you to prepare **study index cards** to store in a big searchable filing cabinet (`document_chunks`):

1. **Never Cut Across Chapter Subheadings or Tables (`##` / `###` First):**
   Instead of counting every 25 lines with a ruler and slicing blindly with scissors—which would cut the *Hardware List Price* table right through the middle—you naturally flip to each **section (`##`) and subsection (`###`)**. If Subsection `1.1 Office Locations` fits comfortably on one index card (under 450 tokens), you copy that whole subsection—table and all—onto a single card!
2. **When One Section Is Too Long for One Card (Paragraph Split + Overlap):**
   Suppose one troubleshooting section is 900 tokens long—twice the size of one index card! You don't slice mid-sentence. You stop at a clean **paragraph break (`\n\n`)** near the bottom of Card 1. Then, at the top of Card 2, you copy the **last paragraph (~60 tokens)** from Card 1 before continuing with the remaining paragraphs. That way, anyone reading Card 2 has the lead-in context and never reads half an instruction out of nowhere.
3. **Stamp the Binder Name + Section Name on Every Card (Context Prepending):**
   Once 60 index cards from 5 different binders are mixed into one big database table, imagine pulling out a card that just says:
   > *"Up to 20% — VP of Commercial Operations — Within 24 business hours"*
   
   20% of *what*? Bonus? Severance? Discount? Because you stamped the top of the card with:
   > **Document:** NordicWorks Group — Commercial Sales & Pricing Playbook (FY2026)  
   > **Section:** 2. Volume Discount Tiers & Approval Matrix (`NW-COM-DSC-26`)
   
   every single card is **100% self-contained**, even when viewed completely alone!

### Real-Life -> Code Mapping

| In Real Life (Index Card Prep) | In Our Codebase (`chunking.py`) | Why They Work the Same Way |
| :--- | :--- | :--- |
| **5 Thick Policy Binders** | `data/documents/*.md` + `manifest.json` | Source documents with titles and structured chapters. |
| **Chapter (`##`) & Subchapter (`###`) Tabs** | `_split_into_sections(markdown_text)` | Natural topic boundaries written by a human author; tables and related rules live inside one section. |
| **Size of One Standard Index Card** | `max_tokens = 450` (~1,800 chars) | Small enough for precise search citations, large enough to hold a complete policy table or runbook step. |
| **Copying the Last Paragraph onto Continuation Card 2** | `overlap_tokens = 60` in `_split_paragraphs_with_overlap()` | Bridges context across two cards when one long section has to be divided. |
| **Rubber-Stamping Book + Chapter at the Top of Every Card** | `_format_chunk_content(document_title, section_title, body)` | Ensures isolated chunks carry full topic context for vector embeddings and keyword search. |
| **Numbered Card Stack (`#0, #1, #2...`)** | `list[ChunkDraft]` (`chunk_index = 0, 1, 2...`) | Preserves exact reading order so you always know where a chunk came from in the original document. |

> [!NOTE]
> **Where the Analogy Stops:** Physical index cards have fixed paper dimensions measured in inches or characters, whereas AI models read **sub-word tokens** (`tiktoken`). A Markdown table full of punctuation pipes (`|`), numbers, and SKU codes like `SKU-ND-X400-W` packs *more tokens per character* than plain English prose—which is why measuring actual tokens (`count_tokens()`) is much more accurate than counting raw characters alone!

---

## 3. Visual Architecture, Flowcharts & Concrete Data Trace

### 3.1 Big-Picture Architecture Flow (Where `chunking.py` Fits)

```mermaid
flowchart LR
    MD["Markdown Files (data/documents/*.md)"] --> ING["ingest.py (Milestone 2.1 Step 4)"]
    DB_DOC["Postgres documents Table (Title & RBAC Roles)"] --> ING
    ING -- "markdown_text + document_title" --> CHK["chunking.py (YOU ARE BUILDING THIS!)"]
    CHK -- "list[ChunkDraft]" --> ING
    ING -- "chunk.content" --> EMB["embeddings.py (768-dim Vectors)"]
    EMB --> DB_CHK["Postgres document_chunks Table (Vector + TSVECTOR)"]
```

Notice how **pure and isolated** `chunking.py` is! It does **not** talk to PostgreSQL, FastAPI, or Google Gemini over the network. It takes strings in and returns `list[ChunkDraft]` out—which makes it super fast, deterministic, and a joy to test!

---

### 3.2 Step-by-Step Execution & Decision Flowchart

```mermaid
flowchart TD
    Start(["chunk_markdown(markdown_text, document_title)"]) --> EmptyCheck{"Is markdown_text blank?"}
    EmptyCheck -- "Yes" --> RetEmpty(["Return []"])
    EmptyCheck -- "No" --> ParseSec["Scan lines (track code fences ```) and group by ## and ### headings"]
    ParseSec --> LoopSec["For each non-empty (section_title, body_text)"]
    LoopSec --> BuildHeader["Build header prefix: Document + Section"]
    BuildHeader --> CalcBudget["Compute body_token_budget = max_tokens - count_tokens(header)"]
    CalcBudget --> FitsCheck{"count_tokens(body_text) <= body_token_budget?"}
    FitsCheck -- "Yes (Fits in 1 chunk!)" --> SingleBody["sub_bodies = [body_text]"]
    FitsCheck -- "No (Oversized section!)" --> SplitPara["Split body_text on paragraph breaks (\\n\\n)"]
    SplitPara --> Accum["Accumulate paragraphs up to body_token_budget with ~60-token tail overlap"]
    Accum --> MultiBody["sub_bodies = [part_1, part_2, ...]"]
    SingleBody --> Emit["Prepend header to each sub_body, count final tokens, append ChunkDraft(chunk_index, None, section_title, content, tokens_count)"]
    MultiBody --> Emit
    Emit --> MoreSec{"More sections left?"}
    MoreSec -- "Yes" --> LoopSec
    MoreSec -- "No" --> ReturnList(["Return list[ChunkDraft]"])
```

---

### 3.3 How Sliding-Window Paragraph Overlap Works Visually

When a single section has 5 paragraphs (`P1`–`P5`) totaling **640 tokens** (exceeding a ~420-token body budget after accounting for a 30-token header):

```mermaid
flowchart LR
    subgraph Section["Oversized Section (640 tokens total)"]
        direction LR
        P1["P1 (160 tok)"] --- P2["P2 (180 tok)"] --- P3["P3 (55 tok)"] --- P4["P4 (140 tok)"] --- P5["P5 (105 tok)"]
    end

    P1 & P2 & P3 --> C1["Chunk A Body: P1 + P2 + P3 (395 tok <= 420)"]
    P3 -. "Carried over as overlap (~55 tok <= 60)!" .-> C2["Chunk B Body: P3 + P4 + P5 (300 tok <= 420)"]
    P4 & P5 --> C2
```

Look closely at **`P3 (55 tok)`**: it appears at the **end of Chunk A** *and* is carried over to the **start of Chunk B** so Chunk B doesn't begin cold without the preceding context!

---

### 3.4 Concrete Data Trace (Watch Real NordicWorks Text Transform!)

Let's trace an **actual excerpt** from [company_handbook.md](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/data/documents/company_handbook.md#L36-L48) (`document_title = "NordicWorks Group — Employee Company Handbook"`) as it travels through your functions:

```text
══════════════════════════════════════════════════════════════════════════════
STAGE 0 — Raw Input String (lines 36–48 of data/documents/company_handbook.md)
══════════════════════════════════════════════════════════════════════════════
"## 2. Working Hours, Hybrid Work & Leave Policies\n"
"\n"
"### 2.1 Standard Schedule & Core Hours\n"
"- **Standard Working Week:** **37.5 hours per week** (7.5 hours per day...\n"
"- **Core Collaboration Hours:** **09:30 to 15:00 CET**...\n"
"\n"
"### 2.2 Hybrid & Remote Work Policy (`NW-POL-HYB-04`)\n"
"- **Office-Based Staff:** May work remotely up to **2 days per week**...\n"
"---"

   │
   │  Step 1: _split_into_sections(markdown_text)
   │    • Sees "## 2. Working Hours..." -> updates current_h2, flushes prior section
   │    • Immediately sees "### 2.1 Standard Schedule..." -> prior buffer had NO body lines,
   │      so NO empty chunk is created! Combines parent + child into breadcrumb:
   │      "2. Working Hours, Hybrid Work & Leave Policies > 2.1 Standard Schedule & Core Hours"
   │    • Strips decorative "---" horizontal rule lines
   ▼
══════════════════════════════════════════════════════════════════════════════
STAGE 1 — Parsed Section Tuples: list[tuple[str, str]]
══════════════════════════════════════════════════════════════════════════════
[
  (
    "2. Working Hours, Hybrid Work & Leave Policies > 2.1 Standard Schedule & Core Hours",
    "- **Standard Working Week:** **37.5 hours per week** (7.5 hours per day...\n"
    "- **Core Collaboration Hours:** **09:30 to 15:00 CET**..."
  ),
  (
    "2. Working Hours, Hybrid Work & Leave Policies > 2.2 Hybrid & Remote Work Policy (`NW-POL-HYB-04`)",
    "- **Office-Based Staff:** May work remotely up to **2 days per week**..."
  )
]

   │
   │  Step 2: Size Check & Context Prepending
   │    • Header = "Document: NordicWorks Group — Employee Company Handbook\n"
   │               "Section: 2. Working Hours... > 2.1 Standard Schedule & Core Hours\n\n"
   │    • Body is ~115 tokens <= body budget (~418 tokens) -> No paragraph split needed!
   │    • Prepend header + body, compute exact tokens_count via tiktoken
   ▼
══════════════════════════════════════════════════════════════════════════════
STAGE 2 — Final Output: list[ChunkDraft]
══════════════════════════════════════════════════════════════════════════════
[
  ChunkDraft(
    chunk_index=3,
    page_number=None,
    section_title="2. Working Hours, Hybrid Work & Leave Policies > 2.1 Standard Schedule & Core Hours",
    content=(
      "Document: NordicWorks Group — Employee Company Handbook\n"
      "Section: 2. Working Hours, Hybrid Work & Leave Policies > 2.1 Standard Schedule & Core Hours\n\n"
      "- **Standard Working Week:** **37.5 hours per week** (7.5 hours per day...\n"
      "- **Core Collaboration Hours:** **09:30 to 15:00 CET**..."
    ),
    tokens_count=147,
  ),
  ChunkDraft(
    chunk_index=4,
    page_number=None,
    section_title="2. Working Hours, Hybrid Work & Leave Policies > 2.2 Hybrid & Remote Work Policy (`NW-POL-HYB-04`)",
    content=(...),
    tokens_count=189,
  )
]
```

Look at `ChunkDraft(chunk_index=3, ...)`: even if you pulled that single object out of a database of 10,000 chunks, a single glance tells you the exact company handbook, the parent chapter (`2. Working Hours...`), the specific sub-policy (`2.1 Standard Schedule...`), the full rule bullets, and its exact token cost (`147`)!

---

## 4. Deep Dive: Core Programming Concepts Behind This Task

### Concept A: Tokens vs. Words & Characters (and Why `450 Tokens ≈ 1,800 Chars`)
Humans read **words** separated by spaces, and Python strings measure length in **characters** (`len(s)`). LLMs and embedding models read **tokens** using an algorithm called **Byte-Pair Encoding (BPE)**.
- Common short English words (`"policy"`, `"office"`, `"hours"`) are **1 token** each (including their leading space!).
- Uncommon words, numbers, Markdown pipes, and product codes get broken into sub-pieces: `"SKU-ND-X400-W"` is **13 characters**, **1 space-separated word**, and **6 tokens** (`["SKU", "-ND", "-X", "400", "-W"]`).
- Across normal English text, **1 token averages ~4 characters**—which is why your task specification says *"~450 tokens (~1,800 chars)"* (`450 × 4 = 1,800`)!

**Engineering Tradeoff — `tiktoken` + `@lru_cache` + Offline Fallback:**
1. Loading a BPE vocabulary table (`tiktoken.get_encoding("cl100k_base")`) parses megabytes of token rules. If you called `tiktoken.get_encoding(...)` inside a loop on every paragraph, your chunker would do slow repeated work. Decorating a tiny helper `_get_tokenizer()` with `@lru_cache(maxsize=1)` loads it **once** in memory and reuses it forever!
2. On a brand-new machine with **no internet access** (like a locked-down CI container or sandbox), `tiktoken` tries to download its vocabulary file on first run and raises an exception if offline. Catching that exception and falling back to `max(1, math.ceil(len(text) / 4))` gives you **exact BPE token counts** whenever `tiktoken`'s cache is available and **100% crash-proof offline behavior** everywhere else!

```python
import math
from functools import lru_cache
import tiktoken


@lru_cache(maxsize=1)
def _get_encoding() -> tiktoken.Encoding | None:
    try:
        return tiktoken.get_encoding("cl100k_base")
    except Exception:
        return None


def count_tokens(text: str) -> int:
    if not text:
        return 0
    encoding = _get_encoding()
    if encoding is not None:
        return len(encoding.encode(text))
    return max(1, math.ceil(len(text) / 4))
```

---

### Concept B: Why Stateful Line Scanning Beats a Clever One-Line Regex
It is tempting to split Markdown with a single regular expression like `re.split(r"^#{2,3}\s+", text, flags=re.M)`. Here is why experienced engineers write a simple 25-line **stateful line scanner** instead:

1. **Code Fence Protection (`in_code_fence`):**
   In [engineering_incident_runbook.md](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/data/documents/engineering_incident_runbook.md#L41-L43), runbook commands sit inside ```` ```bash ... ``` ```` blocks. If a bash block contains `## Restart service`, a regex splits right inside the shell script! Tracking `if stripped.startswith("```"): in_code_fence = not in_code_fence` solves this in 2 lines of super-readable Python.
2. **Parent `##` -> Child `###` Breadcrumbs:**
   When you scan top-to-bottom, you can store `current_h2: str | None` and `current_h3: str | None`:
   - When you hit a new `# ` top-level title: skip repeating the H1 line itself (since we already pass `document_title`!), and any intro metadata/warning text before `## 1.` gets a clean section label like `"Overview"`.
   - When you hit `## 2. Working Hours...`: set `current_h2 = "2. Working Hours..."` and reset `current_h3 = None`! (Forgetting to reset `current_h3` when a new `##` starts is a classic bug!)
   - When you hit `### 2.1 Standard Schedule...`: set `current_h3 = "2.1 Standard Schedule..."`. Now your active breadcrumb is simply `f"{current_h2} > {current_h3}"`!
3. **Zero Empty Chunks:**
   Whenever a heading appears, you only flush the *previous* buffered lines if `body.strip()` is **non-empty**! That automatically eliminates empty chunks when `## 2.` is immediately followed by `### 2.1`!

---

### Concept C: Paragraph Splitting, Markdown Tables, and Avoiding Infinite Overlap Loops
Why does splitting on blank lines (`\n\n`) magically protect **Markdown tables** and **bullet lists**?
Look at any table in our NordicWorks docs:
```markdown
| Tier Name | Support Window |
| :--- | :--- |
| Standard Care | Mon–Fri |
| ArcticGold | Mon–Sat |
```
Every row is separated by a **single newline (`\n`)**, NOT a blank line (`\n\n`)! So when you split an oversized section with `re.split(r"\n\s*\n", body.strip())`, the **entire Markdown table stays in one single paragraph unit**!

Now, how do we accumulate paragraphs up to `max_body_tokens` with `overlap_tokens` (~60 tokens) **without ever risking an infinite loop**?

Let's trace the two subtle edge cases every beginner must guard against:
- **Edge Case 1 — Carrying Over Too Much Overlap:**
  Suppose Chunk 1 ends with a 350-token table. If you blindly carried the entire last paragraph into Chunk 2 as "overlap", Chunk 2 starts *already* 350 tokens full before adding any new text!
  - *Solution:* Walk **backwards** from the end of the just-finished chunk's paragraphs, adding paragraphs to `overlap_buffer` **only while** their combined tokens stay `<= overlap_tokens`. And what if even the single final paragraph was larger than `overlap_tokens` (say 140 tokens)? Take just the **last `overlap_tokens` worth of words/characters** from that final paragraph as a compact tail snippet!
- **Edge Case 2 — One Single Monster Paragraph Exceeds `max_body_tokens`:**
  What if someone writes a single giant 700-token wall of text with *zero* `\n\n` paragraph breaks inside it?
  - *Solution:* Before accumulating, check if an individual paragraph itself has `count_tokens(para) > max_body_tokens`. If so, break that oversized paragraph cleanly along sentence/word boundaries into `max_body_tokens`-sized pieces (stepping forward by `max_body_tokens - overlap_tokens` words/tokens, guaranteeing `step >= 1`). Because every step strictly advances forward, **an infinite loop is mathematically impossible!**

---

### Concept D: Typed Data Structures (`@dataclass(slots=True)`) in Python 3.13
Instead of returning messy dictionaries like `{"idx": 0, "text": "..."}` where a typo like `chunk["contnet"]` crashes in production, Python's `@dataclass` gives you autocomplete, type checking, equality comparisons in `pytest` (`assert chunk1 == chunk2`), and readable `repr` output:

```python
from dataclasses import dataclass


@dataclass(slots=True)
class ChunkDraft:
    chunk_index: int
    page_number: int | None
    section_title: str
    content: str
    tokens_count: int
```
- **`slots=True`** tells Python not to allocate a dynamic `__dict__` hash table for every single chunk instance—making `ChunkDraft` faster and lighter in memory when ingesting thousands of chunks.
- **`int | None`** uses modern Python 3.10+ union syntax (required by Ruff's `UP` rule in our `pyproject.toml` instead of legacy `Optional[int]`).

---

## 5. Step-by-Step Guided Implementation

> [!IMPORTANT]
> **How to Use This Section:** Create `backend/app/services/chunking.py` yourself and build it **one step at a time**. Run the **15-second Micro-Checkpoint** after each step so you see your code working incrementally before moving on!

---

### Step 1: Create `chunking.py`, Imports, Constants & `ChunkDraft`
- **Target File:** `backend/app/services/chunking.py`
- **Goal of This Step:** Define clean module defaults, imports, and the `ChunkDraft` dataclass with exact field names matching the task specification.

#### Building Blocks & Imports
- `from dataclasses import dataclass` — Creates our typed `ChunkDraft` container.
- `from functools import lru_cache` — Caches our `tiktoken` tokenizer instance so it loads only once.
- `import math` and `import re` — Standard library math (`math.ceil`) and regular expressions (matching Markdown headings and blank-line paragraph breaks).
- `import tiktoken` — Tokenizes text accurately into LLM sub-word tokens.

#### How to Implement It
1. Define two clear module-level default constants at the top so magic numbers aren't scattered through your code:
   - `DEFAULT_MAX_TOKENS = 450`
   - `DEFAULT_OVERLAP_TOKENS = 60`
2. Define `@dataclass(slots=True)` `ChunkDraft` with the exact five fields in order:
   ```python
   @dataclass(slots=True)
   class ChunkDraft:
       chunk_index: int
       page_number: int | None
       section_title: str
       content: str
       tokens_count: int
   ```

#### Common Beginner Pitfalls ("If You See This Error...")
- **Pitfall 1 — Field Name Typo (`token_count` vs. `tokens_count`):** Notice both `DocumentChunks` in [document.py](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/backend/app/models/document.py#L77) and this spec use plural **`tokens_count`**. Naming it `token_count` will break tests and ingestion scripts expecting `.tokens_count`!
- **Pitfall 2 — Ruff `UP007` Lint Error:** Importing `Optional` from `typing` and writing `Optional[int]` will fail `uv run ruff check .` because `UP` (`pyupgrade`) is active in [pyproject.toml](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/backend/pyproject.toml#L41). Always write `int | None` and `list[ChunkDraft]`.

#### Micro-Checkpoint (Test Step 1 Now!)
From `backend/`, run:
```bash
cd backend && uv run python -c "from app.services.chunking import ChunkDraft; print(ChunkDraft(0, None, 'Intro', 'Hello', 1))"
```
*Expected output:* `ChunkDraft(chunk_index=0, page_number=None, section_title='Intro', content='Hello', tokens_count=1)`

---

### Step 2: Implement `count_tokens(text: str) -> int`
- **Target File:** `backend/app/services/chunking.py`
- **Goal of This Step:** Accurately measure the token count of any string using `tiktoken` (`cl100k_base`), with a cached encoder and safe offline fallback (`~4 chars/token`).

#### How to Implement It
1. Write a private cached helper `_get_encoding() -> tiktoken.Encoding | None` decorated with `@lru_cache(maxsize=1)` that returns `tiktoken.get_encoding("cl100k_base")` inside a `try / except Exception:` block (returning `None` if offline/unavailable).
2. Write `count_tokens(text: str) -> int`:
   - If `not text` (empty string `""`), return `0`.
   - If `_get_encoding()` returned an encoding, return `len(encoding.encode(text))`.
   - Otherwise, return `max(1, math.ceil(len(text) / 4))`.

#### Common Beginner Pitfalls ("If You See This Error...")
- **Pitfall 1 — Returning `len(text.split())` as Token Count:** `text.split()` counts whitespace words, undercounting Markdown tables, code blocks, and SKUs by 2x–3x (e.g., a 350-word Markdown table can easily be 750 tokens!).
- **Pitfall 2 — Empty String Returning `1`:** Make sure `count_tokens("") == 0` is checked *before* `max(1, ...)`.

#### Micro-Checkpoint (Test Step 2 Now!)
```bash
cd backend && uv run python -c "from app.services.chunking import count_tokens; print(count_tokens(''), count_tokens('NordDrive X400 SKU-ND-X400-W'))"
```
*Expected output:* `0` followed by a positive integer around `8`–`10`.

---

### Step 3: Implement Markdown Heading Parser `_split_into_sections(markdown_text: str)`
- **Target File:** `backend/app/services/chunking.py`
- **Goal of This Step:** Split raw Markdown into an ordered `list[tuple[str, str]]` of `(section_title, section_body)` pairs along `## ` and `### ` headings—respecting fenced code blocks, maintaining `## > ###` breadcrumbs, stripping standalone `---` dividers, and skipping empty body sections.

#### How to Implement It
1. Compile a heading regex at module level:
   ```python
   _HEADING_RE = re.compile(r"^(#{1,3})\s+(.+?)\s*$")
   _HR_RE = re.compile(r"^\s*---+\s*$")
   ```
   Let's read `_HEADING_RE` piece by piece:
   - `^(#{1,3})` — At the start of the line, capture 1, 2, or 3 `#` characters (`group(1)`). Notice a `#### ` H4 heading has 4 `#` followed by space, so `( #{1,3} )\s+` does **not** match `####`, keeping minor H4 notes grouped inside their `###` parent!
   - `\s+(.+?)\s*$` — At least one space after the `#`s (just like `"## "` and `"### "` in the spec!), followed by the clean heading text (`group(2)`).
2. Track state variables as you iterate over `markdown_text.splitlines()`:
   - `in_code_fence = False`
   - `current_h2: str | None = None`
   - `current_h3: str | None = None`
   - `buffer: list[str] = []`
   - `sections: list[tuple[str, str]] = []`
3. Write a tiny inner helper `flush()` inside `_split_into_sections`:
   - Join `buffer` with `"\n"` and `.strip()`.
   - Clear `buffer.clear()`.
   - If the stripped body is empty (`not body`), do nothing and return! *(This prevents empty chunks when `## 2.` is immediately followed by `### 2.1`!)*
   - Determine the `section_title`:
     - If both `current_h2` and `current_h3` exist: `f"{current_h2} > {current_h3}"`
     - Else if `current_h2` exists: `current_h2`
     - Else if `current_h3` exists: `current_h3`
     - Else (preamble lines at the top of the file before `## 1.`): `"Overview"`
   - Append `(section_title, body)` to `sections`.
4. Inside the loop over each `line` in `markdown_text.splitlines()`:
   - Toggle `in_code_fence` whenever `line.lstrip().startswith("```")`, append `line` to `buffer`, and `continue`.
   - If `not in_code_fence`:
     - Check `match = _HEADING_RE.match(line)`:
       - If `level == "#"` (`len(hashes) == 1`): We don't need the H1 title line inside the body because we prepend `document_title` to every chunk! Flush any prior lines and skip appending the `#` line itself.
       - If `level == "##"`: Call `flush()`, set `current_h2 = heading_text`, and **reset `current_h3 = None`**!
       - If `level == "###"`: Call `flush()`, and set `current_h3 = heading_text`.
       - Remember `continue` after handling any matched heading!
     - If `_HR_RE.match(line)` (a standalone `---` divider line outside code blocks): `continue` so decorative dashes don't clutter your chunks.
   - Otherwise, `buffer.append(line)`.
5. **Don't forget the final `flush()` after the `for` loop ends!** (Otherwise the very last section of every file gets dropped!)
6. Return `sections`.

#### Common Beginner Pitfalls ("If You See This Error...")
- **Pitfall 1 — Forgetting `flush()` After the Loop:** Every document will mysteriously lose its final section (e.g., Section 9 of `company_handbook.md` disappears!).
- **Pitfall 2 — Forgetting `current_h3 = None` When a New `## ` Starts:** Without resetting `current_h3`, `## 3. Onboarding & Probation Milestones` (which has no `###` subheadings in `company_handbook.md`!) would inherit `2.3 Annual Leave...` from Section 2 and mislabel itself `"3. Onboarding > 2.3 Annual Leave"`!

#### Micro-Checkpoint (Test Step 3 Now!)
Test your parser against the real Employee Handbook right from your terminal:
```bash
cd backend && uv run python -c "
from pathlib import Path
from app.services.chunking import _split_into_sections
text = Path('../data/documents/company_handbook.md').read_text()
secs = _split_into_sections(text)
print(f'Total sections: {len(secs)}')
for title, body in secs[:4]:
    print(' -', title, f'({len(body)} chars)')
"
```
*Expected output:* Around 15–18 clean sections starting with `Overview`, `1. Company Overview & Regional Offices`, `1. Company Overview & Regional Offices > 1.1 Office Locations & Site Contacts`, etc., with **zero** `0 chars` sections!

---

### Step 4: Implement Paragraph Splitting with ~60-Token Overlap
- **Target File:** `backend/app/services/chunking.py`
- **Goal of This Step:** Write `_split_oversized_body(body: str, max_body_tokens: int, overlap_tokens: int) -> list[str]` so any section body exceeding `max_body_tokens` is cleanly divided on paragraph breaks (`\n\n`) while carrying ~`overlap_tokens` of trailing context into the next chunk.

#### How to Implement It
Break this into two small, crystal-clear helpers so neither function feels overwhelming:

1. **Helper 4A — `_tail_overlap(paragraphs: list[str], overlap_tokens: int) -> list[str]`:**
   Given the list of paragraphs that just formed a completed chunk, build the overlap seed for the *next* chunk:
   - If `overlap_tokens <= 0` or `not paragraphs`, return `[]`.
   - Walk backwards (`for para in reversed(paragraphs):`) accumulating whole trailing paragraphs as long as `collected_tokens + para_tokens <= overlap_tokens`.
   - **What if even the very last paragraph alone is bigger than `overlap_tokens`?** (Very common when a paragraph is 120 tokens and `overlap_tokens = 60`!)
     - If `collected` is still empty, take the **tail words** of `paragraphs[-1]`: split `paragraphs[-1].split()` and grab roughly the last `overlap_tokens` words (shrinking the slice if needed until `count_tokens(snippet) <= overlap_tokens`), returning `[snippet]`.
   - Return `list(reversed(collected))` so the paragraphs stay in natural reading order.

2. **Helper 4B — `_split_single_huge_paragraph(para: str, max_body_tokens: int, overlap_tokens: int) -> list[str]`:**
   Safety valve in case a single paragraph with no `\n\n` breaks is itself larger than `max_body_tokens`:
   - Split by lines (`\n`) or words, accumulating pieces up to `max_body_tokens` and stepping forward by `max(1, len(window) - overlap_step)` words so a giant single paragraph never causes an infinite loop or exceeds the budget.

3. **Main Helper — `_split_oversized_body(body: str, max_body_tokens: int, overlap_tokens: int) -> list[str]`:**
   - First, if `count_tokens(body) <= max_body_tokens`, return `[body]` immediately!
   - Split into raw paragraphs: `raw_paragraphs = [p.strip() for p in re.split(r"\n\s*\n", body.strip()) if p.strip()]`.
   - Expand any individual paragraph whose `count_tokens(p) > max_body_tokens` using `_split_single_huge_paragraph(...)`.
   - Now iterate through `paragraphs` with `current_paras: list[str] = []`:
     - Test what the candidate chunk text `"\n\n".join([*current_paras, para])` would cost in tokens.
     - If `current_paras` is non-empty AND adding `para` exceeds `max_body_tokens`:
       1. Finalize `"\n\n".join(current_paras)` into `chunks`.
       2. Seed the next window with `overlap_seed = _tail_overlap(current_paras, overlap_tokens)`.
       3. Guard: if `"\n\n".join([*overlap_seed, para])` STILL exceeds `max_body_tokens` (because `para` itself is almost `max_body_tokens`!), drop `overlap_seed` (`current_paras = [para]`) so `para` fits cleanly instead of triggering another empty flush. Otherwise set `current_paras = [*overlap_seed, para]`.
     - Else: `current_paras.append(para)`.
   - After the loop, if `current_paras` is non-empty, append `"\n\n".join(current_paras)` to `chunks` (as long as it isn't purely leftover overlap identical to the end of the previous chunk).
   - Return `chunks`.

#### Common Beginner Pitfalls ("If You See This Error...")
- **Pitfall 1 — Emitting a Duplicate Trailing Overlap Chunk:** Make sure you only carry `overlap_seed` forward *when another new `para` is being added*! Since our flush happens *inside* `for para in paragraphs:` right before adding `para`, there will always be new content added after `overlap_seed`.
- **Pitfall 2 — Overlap Exceeding `max_body_tokens`:** Ensure `overlap_tokens = min(overlap_tokens, max_body_tokens // 2)` so an invalid caller argument like `max_tokens=100, overlap_tokens=120` can never break your math.

#### Micro-Checkpoint (Test Step 4 Now!)
Synthesize a long 10-paragraph section (~700 tokens) and verify it splits into 2 chunks with overlapping text:
```bash
cd backend && uv run python -c "
from app.services.chunking import _split_oversized_body, count_tokens
fake_section = '\n\n'.join([f'Paragraph {i}: ' + ('NordDrive policy rule details. ' * 12) for i in range(1, 9)])
parts = _split_oversized_body(fake_section, max_body_tokens=400, overlap_tokens=60)
print('Parts:', len(parts), [count_tokens(p) for p in parts])
print('End of Part 0:', parts[0][-80:])
print('Start of Part 1:', parts[1][:80])
"
```
*Expected output:* `Parts: 2` with each part `<= 400` tokens, and the end of Part 0 appearing right at the start of Part 1!

---

### Step 5: Assemble the Public `chunk_markdown(...)` Function
- **Target File:** `backend/app/services/chunking.py`
- **Goal of This Step:** Connect Steps 1–4 into one clean, well-typed public function that prepends context headers, numbers chunks sequentially from `0`, computes exact `tokens_count`, and returns `list[ChunkDraft]`.

#### Function Signature & Logic
```python
def chunk_markdown(
    markdown_text: str,
    document_title: str,
    *,
    max_tokens: int = DEFAULT_MAX_TOKENS,
    overlap_tokens: int = DEFAULT_OVERLAP_TOKENS,
) -> list[ChunkDraft]:
```
*(Tip: Notice the `*` before `max_tokens`! In Python, `*` makes `max_tokens` and `overlap_tokens` **keyword-only arguments**, preventing someone from accidentally calling `chunk_markdown(text, title, 60, 450)` with the two numbers swapped!)*

Walk through the steps inside `chunk_markdown`:
1. **Guard Blank Input:** If `not markdown_text or not markdown_text.strip()`, return `[]`.
2. **Parse Sections:** `sections = _split_into_sections(markdown_text)`.
3. **Loop & Build Chunks:** Initialize `drafts: list[ChunkDraft] = []` and `chunk_index = 0`:
   - For each `(section_title, section_body)` in `sections`:
     - Build the context prefix:
       ```python
       header = f"Document: {document_title.strip()}\nSection: {section_title}\n\n"
       ```
     - Compute how many tokens remain for the body after the header:
       ```python
       header_tokens = count_tokens(header)
       max_body_tokens = max(64, max_tokens - header_tokens)
       safe_overlap = min(overlap_tokens, max_body_tokens // 3)
       ```
     - Call `sub_bodies = _split_oversized_body(section_body, max_body_tokens, safe_overlap)`.
     - For each `sub_body` in `sub_bodies`:
       - `full_content = f"{header}{sub_body}"`
       - `drafts.append(ChunkDraft(chunk_index=chunk_index, page_number=None, section_title=section_title, content=full_content, tokens_count=count_tokens(full_content)))`
       - Increment `chunk_index += 1`.
4. Return `drafts`.

#### Common Beginner Pitfalls ("If You See This Error...")
- **Pitfall 1 — Resetting `chunk_index = 0` Inside Each Section:** `chunk_index` must count `0, 1, 2, ..., N-1` continuously across the **entire document**, not restart at `0` for every section!
- **Pitfall 2 — Counting Tokens Before Prepending the Header:** Always compute `tokens_count=count_tokens(full_content)` on the **final** string (header + body) so `DocumentChunks.tokens_count` matches the exact text stored in PostgreSQL.

#### Micro-Checkpoint (Test Step 5 Against All 5 Real NordicWorks Documents!)
Run this verification snippet across our actual `manifest.json` and all 5 `.md` files:
```bash
cd backend && uv run python -c "
import json
from pathlib import Path
from app.services.chunking import chunk_markdown

repo_root = Path('..')
manifest = json.loads((repo_root / 'data/documents/manifest.json').read_text())

for item in manifest:
    md_text = (repo_root / item['source_path']).read_text(encoding='utf-8')
    chunks = chunk_markdown(md_text, item['title'])
    max_tok = max(c.tokens_count for c in chunks)
    indices_ok = [c.chunk_index for c in chunks] == list(range(len(chunks)))
    headers_ok = all(item['title'] in c.content and c.section_title in c.content for c in chunks)
    print(f\"{item['filename']:35} -> {len(chunks):2d} chunks | max_tokens={max_tok:3d} | indices_ok={indices_ok} | headers_ok={headers_ok}\")
"
```
*Expected output:* All 5 documents print ~8–18 chunks each, `indices_ok=True`, `headers_ok=True`, and `max_tokens` right within budget!

---

### Final End-to-End Verification Checklist
Before marking this task done, verify all four checks from `backend/`:
- [ ] **Linter passes with zero warnings:** `uv run ruff check app/services/chunking.py`
- [ ] **All 5 NordicWorks docs chunk cleanly** (run the Step 5 checkpoint above—every chunk has `tokens_count > 0`, `page_number is None`, sequential `chunk_index`, and prepended `Document:` + `Section:` lines).
- [ ] **Tables remain whole:** Print the chunk from `sales_pricing_playbook.md` containing `"SKU-ND-X400-M"` and confirm both the Markdown table header row (`| Product Name | Model SKU | ...`) and all 5 product rows live inside the **same** chunk.
- [ ] **Oversized section test:** Feed a synthetic 1,000-token Markdown section into `chunk_markdown(...)` and confirm it produces multiple chunks with `tokens_count <= 450` (plus tiny tolerance if any) and overlapping context between consecutive chunks.

---

## 6. Check Your Understanding (Questions for You!)

Write your answers directly inside the `> ` quote blocks below in your own words—bullet points and rough explanations are completely welcome! Try answering on your own first before peeking at a hint. When you're finished, tell me and I'll review your answers with you!

---

### Part A: Core Concepts (In Your Own Words)

#### Q1. Heading-First vs. Fixed-Character Chunking
Suppose a colleague asks: *"Why did we write 120 lines of Markdown-aware chunking code instead of a 1-line loop `[text[i:i+1800] for i in range(0, len(text), 1800)]`?"* Using a concrete example from our NordicWorks documents (like a pricing table or fault-code runbook), how would you explain what breaks with fixed-character slicing?

<details>
<summary>💡 Need a hint? (Click to expand after trying on your own)</summary>

Think about what happens to a multi-row Markdown table if row 5 gets separated from row 1's column headers, or what happens if a warning callout gets separated from the command right below it.
</details>

**Your answer:**
> 

---

#### Q2. Why Prepend `Document:` and `Section:` to Every Chunk?
`DocumentChunks` already has a foreign key `document_id` pointing to the `documents` table (which stores `Documents.title`). Why do we *still* prepend `Document: <title>\nSection: <section_title>` directly into `ChunkDraft.content` instead of only storing the raw paragraph text?

<details>
<summary>💡 Need a hint? (Click to expand after trying on your own)</summary>

Remember what happens in Milestone 2.1 Step 3 & Step 4: `chunk.content` is fed directly into the embedding model (`Vector(768)`) AND into PostgreSQL `to_tsvector('english', content)`. What if a user searches `"executive severance"` or `"Sales Pricing Playbook discount"`, and those exact words appeared in the title/heading rather than the bullet text?
</details>

**Your answer:**
> 

---

#### Q3. Tokens vs. Words & Characters
Why does the task say *"~450 tokens (~1,800 chars)"*—where does that `4x` ratio come from? And why might a Markdown table full of SKUs like `SKU-ND-X400-W` and `|` symbols have **many more tokens** than `len(text.split())` would suggest?

<details>
<summary>💡 Need a hint? (Click to expand after trying on your own)</summary>

Compare how `str.split()` treats `"| SKU-ND-X400-W |"` (3 items) vs. how a sub-word BPE tokenizer (`tiktoken`) breaks hyphens, uppercase prefixes, numbers, and punctuation pipes into pieces.
</details>

**Your answer:**
> 

---

### Part B: Debugging & "What Would Happen If..."

#### Q4. The Missing Reset Bug
In `_split_into_sections`, when your loop encounters a new `## ` heading (level 2), you update `current_h2 = heading_text` AND set `current_h3 = None`. What exact bug would appear in `company_handbook.md` if you forgot `current_h3 = None`?

<details>
<summary>💡 Need a hint? (Click to expand after trying on your own)</summary>

Look at `company_handbook.md` Section 2 (which ends with `### 2.3 Annual Leave, Sick Leave & Parental Leave`) followed immediately by `## 3. Onboarding & Probation Milestones` (which has NO `###` subheadings!). What breadcrumb string would Section 3 accidentally receive?
</details>

**Your answer:**
> 

---

#### Q5. The Fenced Code Block Trap
Suppose `engineering_incident_runbook.md` contains this troubleshooting block:
````markdown
### 3.2 Rollback Execution Steps
```bash
## Step A: Put controller in maintenance lock
nordctl --unit <drive-id> state set MAINTENANCE-LOCK
```
````
What would happen if `_split_into_sections` did **not** track `in_code_fence` when scanning lines?

<details>
<summary>💡 Need a hint? (Click to expand after trying on your own)</summary>

Look at line 3 above: `## Step A: Put controller in maintenance lock` starts with `## `! How would `_HEADING_RE` treat it if `in_code_fence` wasn't checked, and what would happen to the opening ```` ```bash ```` vs. closing ```` ``` ```` backticks across the two resulting chunks?
</details>

**Your answer:**
> 

---

#### Q6. Empty Heading Blocks & Trailing Flush
Two classic parser bugs happen at section boundaries:
1. `## 2. Working Hours` is immediately followed on the next non-blank line by `### 2.1 Standard Schedule` with zero text in between.
2. The `for line in markdown_text.splitlines():` loop finishes without calling `flush()` one final time after the loop.

What symptom would each of those two bugs cause in your returned `list[ChunkDraft]`?

<details>
<summary>💡 Need a hint? (Click to expand after trying on your own)</summary>

Trace the `buffer` list at the moment `### 2.1` arrives (what is inside `buffer`?), and trace `buffer` at the very last line of the file when there are no more headings left to trigger `flush()`.
</details>

**Your answer:**
> 

---

### Part C: Engineering Tradeoffs & Interview Readiness

#### Q7. Choosing Chunk Size (`450` vs. `50` vs. `5,000` Tokens)
In a technical interview, an engineer asks: *"Why did you pick ~450 tokens with ~60-token overlap? Why not 40-token chunks, or 4,000-token chunks?"* Explain the tradeoff between chunks being **too tiny** vs. **too huge** for vector search and RAG!

<details>
<summary>💡 Need a hint? (Click to expand after trying on your own)</summary>

Think about two competing forces: (1) **Embedding precision** (a 4,000-token chunk blurs 8 different topics into one single 768-number vector average!), vs. (2) **Completeness of context** (a 40-token chunk is just one sentence fragment without surrounding rules or table rows).
</details>

**Your answer:**
> 

---

#### Q8. Why `@lru_cache` + Offline Fallback on `count_tokens()`?
Why did we wrap `tiktoken.get_encoding("cl100k_base")` inside `@lru_cache(maxsize=1)` with a fallback to character estimation instead of calling `tiktoken.get_encoding("cl100k_base")` directly inside `count_tokens()`?

<details>
<summary>💡 Need a hint? (Click to expand after trying on your own)</summary>

Think about both **performance** (how many times `count_tokens` gets called while chunking 100 documents) and **reliability in CI/offline environments** (how `tiktoken` fetches its vocabulary file on first run).
</details>

**Your answer:**
> 

---

#### Q9. Pure Functions & Testability
Notice that `chunk_markdown(markdown_text, document_title)` takes plain Python strings and returns `list[ChunkDraft]` without touching SQLAlchemy `Session`, `.env`, or file paths on disk. Why is separating **pure data transformation (`chunking.py`)** from **database/file I/O (`ingest.py`)** such a powerful software engineering habit?

<details>
<summary>💡 Need a hint? (Click to expand after trying on your own)</summary>

Think about what you need to set up in `pytest` to test `chunk_markdown()` (0 databases, 0 temp files, runs in 5 milliseconds!) compared to testing a function that mixes SQL queries, file reading, and string parsing all inside one giant function.
</details>

**Your answer:**
> 

---

## 7. Reference Shelf & Quick-Lookup Cheat Sheet

### 7.1 Python & Library Quick-Syntax Cheat Sheet

| Task / Pattern | Python 3.13 Idiom / Snippet | Why / Gotcha |
| :--- | :--- | :--- |
| **Memory-efficient typed record** | `@dataclass(slots=True)`<br>`class ChunkDraft: ...` | Auto-creates `__init__`, `__repr__`, `__eq__`; `slots=True` reduces RAM overhead. |
| **Modern nullable & list type hints** | `page_number: int \| None`<br>`def fn() -> list[ChunkDraft]:` | Required by Ruff `UP` (`pyupgrade`) rule in `pyproject.toml`; avoid `Optional[...]` / `List[...]`. |
| **Keyword-only default parameters** | `def chunk_markdown(text: str, title: str, *, max_tokens: int = 450):` | Everything after `*` must be passed by name (`max_tokens=300`), preventing positional mix-ups. |
| **Cache expensive initialization once** | `@lru_cache(maxsize=1)`<br>`def _get_encoding(): ...` | Runs the function body on the 1st call and returns the cached object in $O(1)$ on every call after. |
| **Count BPE tokens with `tiktoken`** | `enc = tiktoken.get_encoding("cl100k_base")`<br>`n = len(enc.encode(text))` | Counts sub-word tokens accurately without needing an API key. |
| **Match `#`, `##`, `###` headings** | `re.compile(r"^(#{1,3})\s+(.+?)\s*$")` | `group(1)` gives `"#"` / `"##"` / `"###"`; `group(2)` gives trimmed heading title. |
| **Split text on blank lines (paragraphs)** | `re.split(r"\n\s*\n", body.strip())` | Handles both `\n\n` and blank lines containing stray spaces `\n   \n` while keeping `\n` tables intact! |
| **Unpack list into new list cleanly** | `candidate = [*current_paras, next_para]` | Clean Pythonic way to preview appending without mutating `current_paras` first. |
| **Lint just your new file** | `cd backend && uv run ruff check app/services/chunking.py` | Catches unused imports, formatting issues, bugbear traps, and Python 3.13 style upgrades immediately. |

---

### 7.2 Connected Files in This Repository
- [01-chunking-and-ingestion-pipeline.md](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/docs/milestones/2/01-chunking-and-ingestion-pipeline.md) — Milestone 2.1 specification showing how `chunking.py` feeds into `embeddings.py` (Step 3) and `ingest.py` (Step 4).
- [02-rbac-sql-vector-and-fts-search.md](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/docs/milestones/2/02-rbac-sql-vector-and-fts-search.md) — Milestone 2.2 specification showing how `DocumentChunks.content`, `embedding`, and `content_tsv` are queried with SQL RBAC.
- [document.py](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/backend/app/models/document.py#L61-L90) — SQLAlchemy `Documents` and `DocumentChunks` table definitions (`chunk_index`, `page_number`, `content`, `tokens_count`).
- [manifest.json](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/data/documents/manifest.json) — Metadata manifest mapping all 5 NordicWorks `.md` files to their `title`, `department`, `classification`, and `allowed_roles`.
- [company_handbook.md](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/data/documents/company_handbook.md) & [engineering_incident_runbook.md](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/data/documents/engineering_incident_runbook.md) — Great real test inputs containing tables, empty parent `##` headings, `---` dividers, and fenced ```` ```bash ```` blocks.
- [pyproject.toml](file:///Users/hasithanilwakka/projects/personal_projects/erterpriseops-ai/entops-ai/backend/pyproject.toml) — Backend dependencies (`tiktoken>=0.14.0`) and active Ruff lint rules (`E`, `W`, `F`, `I`, `B`, `UP`).

---

### 7.3 Official Documentation & Further Reading
- **[Python `dataclasses` Official Docs](https://docs.python.org/3/library/dataclasses.html)** — *Best for:* Understanding `@dataclass`, `slots=True`, `frozen=True`, and default field factories when designing clean data containers.
- **[Python `functools.lru_cache` Docs](https://docs.python.org/3/library/functools.html#functools.lru_cache)** — *Best for:* Seeing how memoization caches expensive startup objects (like tokenizers, settings, or ML clients) in memory.
- **[Python Regular Expressions (`re`) HOWTO](https://docs.python.org/3/howto/regex.html)** — *Best for:* Gentle, beginner-friendly walkthrough of regex anchors (`^`, `$`), quantifiers (`+`, `+?`), and capture groups `(...)`.
- **[OpenAI `tiktoken` Repository & Guide](https://github.com/openai/tiktoken)** — *Best for:* Learning how Byte-Pair Encoding (`cl100k_base`) splits text into sub-word tokens and why LLMs don't read raw characters.
- **[Anthropic Engineering: Contextual Retrieval](https://www.anthropic.com/news/contextual-retrieval)** — *Best for:* Classic real-world engineering write-up proving why prepending document & section context onto RAG chunks slashes retrieval failure rates by nearly 50%.
- **[Pinecone Learning Center: Chunking Strategies for LLM Applications](https://www.pinecone.io/learn/chunking-strategies/)** — *Best for:* Visual intuition comparing fixed-size chunking, recursive paragraph chunking, and structure-aware Markdown chunking.
