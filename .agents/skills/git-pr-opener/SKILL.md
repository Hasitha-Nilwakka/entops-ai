---
name: git-pr-opener
description: >-
  Pushes the current feature branch and opens a GitHub Pull Request using the shared
  PR template (.github/PULL_REQUEST_TEMPLATE.md). Use when the user asks to open a PR.
---

# Git PR Opener

Push the active feature branch and open a Pull Request strictly following `.github/PULL_REQUEST_TEMPLATE.md`.

## Steps

1. Confirm current branch is not `main` (`git branch --show-current`) and review commits (`git log main..HEAD --oneline`) and diff summary (`git diff main...HEAD --stat`).
2. Read `.github/PULL_REQUEST_TEMPLATE.md`.
3. Push the branch to origin (`git push -u origin <branch>`).
4. Fill in every section of `.github/PULL_REQUEST_TEMPLATE.md` accurately (including `Closes #<issue-number>` if an issue exists, exact files/changes, and actual verification commands run).
5. Open the PR via `gh pr create --base main --title "<title>" --body "<body>"`.
6. Return the PR number and URL.
