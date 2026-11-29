# Master Blueprint & Quality Rubric for `learn-implement/<relevant-title>.md`

Every guide generated in `learn-implement/` must follow this blueprint and put **maximum effort** into clarity, visual intuition, real-world grounding, and actionable step-by-step guidance for an entry-level programming student.

---

## Markdown Skeleton

```markdown
# Learn & Implement: <Clear, Human-Friendly Task Title>

> **Task Source:** <Link to milestone doc / GitHub issue / pasted task summary>  
> **Estimated Study + Build Time:** ~<X> hours (<Y> min reading, <Z> min coding & testing)  
> **Prerequisites:** <What the student already built or knows>  
> **Files You Will Touch:**
> - `<path/to/file1>` *(create / update — 1-line purpose)*
> - `<path/to/file2>` *(create / update — 1-line purpose)*

### What You Will Master in This Guide
- **<Outcome 1>:** ...
- **<Outcome 2>:** ...
- **<Outcome 3>:** ...

---

## 1. What Is This Task Really About? (Plain-English Breakdown)

### The Big Picture
<!-- Explain what we are building in simple, everyday language with zero jargon. -->

### Why Do We Need This? (What Goes Wrong Without It)
<!-- Show the real problem this solves—why a naive shortcut fails in a real app. -->

### Inputs -> Processing -> Outputs
- **Input:** ...
- **What Happens Inside:** ...
- **Output:** ...

### How It Plugs Into Our Existing Codebase
<!-- Reference actual existing files, tables, and configs with clickable file:// links. -->

### Jargon Buster (New Terms Translated to Plain English)
| Term | Plain-English Meaning | Where You'll See It in This Task |
| :--- | :--- | :--- |
| **<Term 1>** | ... | ... |
| **<Term 2>** | ... | ... |

---

## 2. Real-Life Analogy & Mental Model

### Imagine: <Vivid Everyday Scenario>
<!-- Walk through a rich, relatable real-world story (library, kitchen, airport, post office, etc.) that mirrors every step of the software task. -->

### Real-Life -> Code Mapping
| In Real Life (<Analogy>) | In Our Codebase | Why They Work the Same Way |
| :--- | :--- | :--- |
| ... | ... | ... |

> [!NOTE]
> **Where the Analogy Stops:** <1–2 sentences clarifying where actual computer behavior differs from the real-world metaphor so no false assumptions form.>

---

## 3. Visual Architecture, Flowcharts & Concrete Data Trace

### 3.1 Big-Picture Architecture Flow
```mermaid
flowchart LR
    %% Quote all labels containing (), [], :, or /
    A["Input Source"] --> B["Processing Step (Detail)"]
    B --> C["Database / Output"]
```

### 3.2 Step-by-Step Execution & Decision Flowchart
```mermaid
flowchart TD
    Start(["Start Task"]) --> Check{"Condition?"}
    Check -- "Yes" --> BranchA["Handle Case A"]
    Check -- "No" --> BranchB["Handle Case B"]
```

### 3.3 Concrete Data Trace (Watch One Real Input Transform!)
<!-- Pick ONE real sample input from the project and show exact values at each stage: -->
```text
STAGE 0 (Raw Input):
  "..."

   │  Step 1: <Function / Action>
   ▼
STAGE 1 (Intermediate Data):
  { ... }

   │  Step 2: <Function / Action>
   ▼
STAGE 2 (Final Stored / Returned Output):
  { ... }
```

---

## 4. Deep Dive: Core Programming Concepts Behind This Task

### Concept A: <Concept Name>
- **What it is:** ...
- **Why engineers do it this way (Tradeoffs):** ...
- **Mini-Example in Isolation:**
  ```python
  # 5-10 lines demonstrating JUST this one idea clearly
  ```

<!-- Repeat for Concept B, C, D as needed -->

---

## 5. Step-by-Step Guided Implementation

> [!IMPORTANT]
> **How to Use This Section:** Build **one step at a time** and run each **Micro-Checkpoint** before moving to the next step. Type the code yourself and read the inline explanations so every line clicks!

### Step 1: <Clear Imperative Step Title>
- **Target File:** `<exact/path/to/file>`
- **Goal of This Step:** <1-2 sentences>

#### Building Blocks & Imports
<!-- Explain each import/tool needed and why. -->

#### How to Implement It
1. **<Sub-step 1>:** ...
2. **<Sub-step 2>:** ...

<!-- Provide clear type signatures, structural scaffolding, exact library/SQL API call syntax with every argument explained, and annotated code guidance. -->

#### Common Beginner Pitfalls ("If You See This Error...")
- **Pitfall 1:** *Symptom / Error message* -> **Why it happens** -> **How to fix it**.
- **Pitfall 2:** *Symptom / Error message* -> **Why it happens** -> **How to fix it**.

#### Micro-Checkpoint (Test Step 1 Now!)
```bash
# Fast 15-second command to prove Step 1 works
```
*Expected output:* `...`

---

<!-- Repeat for Step 2, Step 3, Step 4... -->

### Final End-to-End Verification Checklist
- [ ] Run linter: `...`
- [ ] Run automated tests: `...`
- [ ] Verify idempotency / edge cases: `...`

---

## 6. Check Your Understanding (Questions for You!)

Write your answers directly inside the `> ` quote blocks below in your own words—bullet points and rough explanations are totally fine! Try answering **before** clicking any hint. When you're finished, ask me to review your answers!

### Part A: Core Concepts (In Your Own Words)

#### Q1. <Question Title>
<Question prompt>

<details>
<summary>💡 Need a hint?</summary>

<Gentle conceptual nudge>
</details>

**Your answer:**
> 

---

### Part B: Debugging & "What Would Happen If..."

<!-- Q4–Q6: Failure modes, missing lines, edge-case inputs -->

---

### Part C: Architecture Tradeoffs & Interview Practice

<!-- Q7–Q9: Explaining "why we built it this way" to an interviewer -->

---

## 7. Reference Shelf & Quick-Lookup Cheat Sheet

### 7.1 Syntax & API Quick Cheat Sheet
| Task / Operation | Exact Code / Command Pattern | Notes / Gotchas |
| :--- | :--- | :--- |
| ... | `...` | ... |

### 7.2 Connected Files in This Repository
- [filename](file:///absolute/path/to/file) — <What to look at in this file>

### 7.3 Official Documentation & Further Reading
- **[Resource Title](https://...)** — *Best for:* <1-sentence explanation of when and why to consult this doc>.
```

---

## Quality Checklist Before Finishing

- [ ] **Beginner Empathy:** Every single technical word is explained in plain English before or at its first use.
- [ ] **Real-World Grounding:** Analogies map 1-to-1 onto actual classes/functions/tables in our codebase, and the boundary of the analogy is stated.
- [ ] **Diagram Validity:** At least 2–3 Mermaid diagrams are included; all special-character node labels are double-quoted; zero HTML tags in diagram labels; plus 1 concrete sample-data trace.
- [ ] **Guided Implementation:** Broken into small, testable steps with imports explained, pitfalls highlighted, and micro-checkpoints after *every* step.
- [ ] **Interactive Worksheet:** 7–10 questions across 3 difficulty tiers, each with a `<details>` hint and `**Your answer:**` block.
- [ ] **Reference Vault:** Practical syntax cheat sheet + clickable repo file links + annotated authoritative external docs.
- [ ] **Zero Premature Implementation:** No production code files were modified—only `learn-implement/<relevant-title>.md` was written.
