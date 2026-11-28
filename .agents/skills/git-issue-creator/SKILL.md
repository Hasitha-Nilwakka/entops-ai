---
name: git-issue-creator
description: >-
  Creates a well-structured GitHub issue using the shared repository issue template
  (.github/ISSUE_TEMPLATE/task.md). Use when the user asks to generate or open a GitHub issue.
---

# Git Issue Creator

Create a GitHub issue strictly following the shared template at `.github/ISSUE_TEMPLATE/task.md`.

## Steps

1. Read `.github/ISSUE_TEMPLATE/task.md` (strip the YAML frontmatter when building the issue body).
2. Fill in Goal, Milestone Reference, Scope & Tasks, and Acceptance Criteria based on the user's request or referenced milestone doc.
3. Run `gh issue create --title "<title>" --body "<body>"` (with appropriate `--label` if it exists in the repo).
4. Return the created issue number and URL.
