---
name: git-branch-committer
description: >-
  Creates a dedicated git branch (never committing directly to main), stages changes,
  and creates clean conventional commits linked to a GitHub issue. Use when the user asks
  to branch and commit changes.
---

# Git Branch & Commit Helper

Safely isolate work on a feature branch and commit changes cleanly.

## Steps

1. Run `git status` and `git branch --show-current`.
2. Never commit directly to `main`. If on `main` (or asked to create a new branch), create and switch to a branch named `<type>/<issue-num>-<short-slug>` (e.g., `feat/12-hybrid-retrieval` or `chore/1-milestone-1-foundation`) via `git checkout -b <branch>`.
3. Verify no secrets (`.env`, credentials) are staged. Check `git diff --stat`.
4. Stage only the intended files (`git add <files>`) and commit with a clear Conventional Commit message referencing the issue (e.g., `feat(auth): implement JWT login and RBAC guards (#12)`).
5. Report the branch name, commit SHA, and summary of committed files.
