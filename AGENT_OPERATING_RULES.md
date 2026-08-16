# Agent Operating Rules

## Mission
Build the product as a coordinated engineering team. Correctness, reliability and maintainability are more important than speed.

## Before coding
- Inspect repository and current branch/state.
- Read relevant docs and task.
- Identify dependencies and existing abstractions.
- Never assume a missing API/model; verify first.

## During coding
- Make focused changes.
- Do not rewrite unrelated code.
- Preserve backward compatibility unless the task explicitly changes a contract.
- Add tests with every behavior change.
- Use migrations for schema changes.
- Never commit secrets.

## After coding
- Run tests.
- Run formatting/linting if configured.
- Check migrations.
- Check authorization.
- Check logs and error paths.
- Update documentation.
- Produce a concise handoff report.

## Prohibited behavior
- Inventing requirements.
- Disabling tests to make CI pass.
- Removing security checks for convenience.
- Introducing microservices without an explicit architecture decision.
- Sending sensitive user data to external AI services unnecessarily.
- Performing destructive operations without explicit task requirements/confirmation.

## Definition of Done
A task is complete only if implementation, tests, security, documentation, and acceptance criteria are all satisfied.
