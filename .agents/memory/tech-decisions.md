---
type: project
created: 2026-07-18
updated: 2026-08-14
---

# Technical Decisions

- Component metadata uses SemVer while the toolkit release keeps CalVer.
- `manifest.json` and `manifest.lock.json` must remain synchronized with component frontmatter.
- Enforced UUID Primary Keys (`common.models.UUIDModel`) and Hard-Delete cascading structures.
- Backend code standards managed via `ruff` checks and formatters configured in `backend/pyproject.toml`.
- Frontend code standards managed via ESLint Flat configs (`frontend/eslint.config.js`) and Prettier (`frontend/.prettierrc`).
- Logs must be structured via `structlog` (Local: ConsoleRenderer, Production: JSONRenderer).
- Authenticated HTTP calls trace unique Request IDs via `RequestIDMiddleware` (`X-Request-ID` response headers).
- DRF Exceptions wrapped in global centralized format: `{"error": {"code": ..., "message": ..., "request_id": ...}}`.
- Authentication uses passwordless OTP verifications generated and sent via Telegram Bot (fallback mock console logs if `TELEGRAM_BOT_TOKEN` is unset).
- Frontend tests standard: Vitest (unit/component) and Playwright (E2E integrations).
