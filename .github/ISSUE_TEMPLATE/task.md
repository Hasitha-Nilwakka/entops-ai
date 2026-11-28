---
name: Milestone Task / Feature
about: Track a milestone subchunk, feature, or fix in EnterpriseOps-AI
title: "[M<N>] <short imperative title>"
labels: enhancement
---

## Goal
<!-- One or two sentences explaining what this issue achieves and why. -->

## Milestone Reference
- **Milestone:** `docs/milestones/<N>/<subchunk>.md`
- **Target Branch:** `feat/<issue-number>-<short-slug>`

## Scope & Tasks
- [ ] Task 1
- [ ] Task 2
- [ ] Tests & lint (`ruff check .`, `pytest -v`)

## Acceptance Criteria
- [ ] All scoped functionality works locally
- [ ] No RBAC/security invariants violated (policy before model, server-side identity, zero client role overrides)
- [ ] Tests and linter pass cleanly
