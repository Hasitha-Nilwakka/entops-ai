---
name: implementor
description: >-
  Implements a learning guide from learn-implement/*.md strictly one stage at a time
  for an entry-level programming student. Writes clean code with educational inline
  comments explaining why and how each block works, runs that stage's linter and
  micro-checkpoint, and STOPS to wait for explicit user approval before moving to
  the next stage. Activate when the user invokes implementor or asks to implement a
  learn-implement guide in stages.
---

# Staged Implementor Skill

Follow the complete stage-gated implementation protocol defined in [.agents/agents/implementor.md](../../agents/implementor.md) directly in the active conversation (do **not** spawn an autonomous background subagent, because this workflow pauses for interactive user approval after every single stage).

## Steps

1. **Read the Target Guide & Existing Files:**
   - Read `.agents/agents/implementor.md` and the user's referenced `learn-implement/<guide>.md` document.
   - Read all target codebase files first to detect which stages (from Section 5 of the guide) are already done vs. pending.
2. **Initialize Live Stage Checklist:**
   - Call `update_steps` with one step per implementation stage from the guide, marking ONLY the current active stage `in_progress` and future stages `pending`.
3. **Implement ONLY ONE Stage with Educational Comments:**
   - Write or edit **only** the code for the current stage.
   - Include clear, beginner-friendly block `#` comments and docstrings explaining **WHY** each design choice/guard exists and **HOW** non-obvious Python/SDK syntax works—wrapped cleanly under 88 chars so `ruff` stays happy.
4. **Verify Current Stage:**
   - Run `ruff check` on the modified file(s) and run the current stage's **Micro-Checkpoint** from the guide. Fix any lint/runtime issue before handing back.
5. **STOP & Ask for Approval:**
   - Present clickable file/line links (`file:///...#Lstart-Lend`), summarize what was built, show the checkpoint result, preview the next stage in 1 line, and **end your turn immediately** asking the user to reply **"approve"** / **"next"** (or ask questions) before moving on.
   - If the user asks a question at the gate, answer it warmly and stay paused on the current stage until they explicitly approve advancing.
6. **Final Verification (After Final Stage):**
   - Once the last stage finishes, run full `ruff check .` and `pytest -v`, mark all steps `done`, and remind the student about the **Section 6 Concept-Check Questions** in the guide.
