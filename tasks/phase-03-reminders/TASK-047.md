# TASK-047 — Scheduler recovery

**Phase:** Reminder Engine
**Priority:** P0
**Dependencies:** TASK-046
**Owner:** Backend Agent

## Objective
Implement **Scheduler recovery** as a production-quality part of the NOVA Personal Productivity & Reminder Assistant.

## Required Process
1. Read `docs/00_PROJECT_VISION.md`.
2. Read the architecture and domain documents relevant to this task.
3. Inspect the existing implementation before changing anything.
4. Reuse existing abstractions instead of duplicating logic.
5. Implement the smallest coherent change that satisfies the requirements.
6. Add/update automated tests.
7. Run the relevant test suite.
8. Check migrations, API contracts, security, logging, and error handling where applicable.
9. Update documentation when contracts or behavior change.

## Technical Expectations
- Follow Django/DRF conventions and project architecture.
- Keep business rules out of presentation code when they belong in services.
- Validate all external input.
- Scope user-owned resources to the authenticated user.
- Use timezone-aware datetimes.
- Make background operations idempotent.
- Avoid speculative abstractions unrelated to this task.

## Acceptance Criteria
- [x] After worker/server restart, pending reminders are reconstructed from persistent state.
- [x] No reminder is silently lost.
- [x] Recovery does not create duplicate logical occurrences.
- [x] Restart/recovery tests pass.

## Deliverables
- Production-quality implementation for TASK-047.
- Automated tests covering normal and important edge cases.
- Migration(s) if schema changes are required.
- API/UI documentation updates where applicable.

## Done Definition
The task is **DONE** only when all acceptance criteria pass, tests are green, no known regression is introduced, and the implementation is consistent with the architecture.

## Agent Handoff
At completion, report:
- files created/changed
- tests executed and results
- migrations created
- API/UI changes
- known limitations
- recommended next task
