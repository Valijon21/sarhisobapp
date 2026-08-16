---
type: project
created: 2026-05-25
updated: 2026-08-14
---

# Project Conventions

## Git Workflow
- Follow **GitHub Flow** branching model.
- Topic branches checkout directly from `main`. Name format: `feature/TASK_ID-short-description` (e.g., `feature/TASK-012-user-registration`) or `bugfix/...`.
- Pull Requests follow default template `.github/pull_request_template.md` guidelines.
- Merge strategy uses **Rebase and Merge** or **Squash and Merge** to maintain neat historical graphs.

## Git Commit Quality Guards (Pre-commit)
- All local commits run automated validation hook scripts configured in `.pre-commit-config.yaml` verifying trailing whitespaces, valid yaml, and ruff checks.

## Supported AI platforms (AG Kit)
- AG Kit **only supports Gemini CLI and Google Antigravity**.
- Do not claim compatibility with Claude Code, Cursor, Copilot, Windsurf, or other assistants unless the user explicitly expands scope.
- Copy on the website, docs, FAQ, README, and marketing should describe AG Kit as a toolkit for Gemini CLI / Antigravity-style agent setups.

## AG Kit Agent & Skill Protocol
- Always apply standard agent roles in `.agents/agent/` and skill guides in `.agents/skills/` before executing major implementations or frontend/backend modules.
- Ensure request routing and specialized skill announcements are completed on every engineering session.
