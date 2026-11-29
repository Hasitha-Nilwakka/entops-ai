# Learn & Implement Workflow (`learn-implement/`)

This directory powers a **two-stage interactive learning & pair-programming workflow** designed to help you deeply understand every concept and every line of code you ship:

1. **`programming-mentor`** ([.agents/agents/programming-mentor.md](../.agents/agents/programming-mentor.md) / [.agents/skills/learn-implement](../.agents/skills/learn-implement/SKILL.md)) — Researches the codebase and writes a textbook-grade guide inside `learn-implement/<topic>.md` (*without* touching your app code).
2. **`implementor`** ([.agents/agents/implementor.md](../.agents/agents/implementor.md) / [.agents/skills/implementor](../.agents/skills/implementor/SKILL.md)) — Reads a `learn-implement/<topic>.md` guide and builds it **one stage at a time**, adding clear educational comments, running that stage's micro-checkpoint, and **pausing for your approval** before moving to the next stage!

---

## Step 1: Generate a Deep-Dive Guide (`programming-mentor`)

Paste a task description or `@`-mention a milestone file:

```text
@[.agents/agents/programming-mentor.md] <paste task or @[docs/milestones/...]>
```

Every generated `learn-implement/<topic>.md` guide includes:
1. **Plain-English Breakdown & Jargon Buster**
2. **Real-Life Analogies & 1-to-1 Code Mapping**
3. **Visual Mermaid Flowcharts & Concrete Data Trace**
4. **Core Programming Concepts Deep Dive**
5. **Step-by-Step Guided Implementation (Stages + Micro-Checkpoints)**
6. **Concept-Check Worksheet** (collapsible hints + `> ` answer boxes)
7. **Reference Shelf & Quick-Syntax Cheat Sheet**

---

## Step 2: Build Stage-by-Stage with Approval Gates (`implementor`)

Point `implementor` at any guide in `learn-implement/` when you want guided, stage-by-stage implementation with detailed code comments:

```text
@[.agents/agents/implementor.md] @[learn-implement/m2-01-embedding-provider.md]
```

How `implementor` works:
- Implements **Stage 1 only**, writes beginner-friendly inline `#` comments explaining *why* and *how* each block works, runs `ruff` + Stage 1's micro-checkpoint, and **stops**.
- You review the commented code, ask any questions about lines you want unpacked further, and reply **`approve`** (or **`next`**) to unlock Stage 2—repeating until all stages pass end-to-end verification!

---

## Step 3: Check Your Understanding

Fill in your answers inside the `**Your answer:**` blocks in Section 6 of any `learn-implement/<topic>.md` file, then ask for personalized mentor feedback:

```text
@[.agents/agents/programming-mentor.md] review my answers in @[learn-implement/<topic>.md]
```
