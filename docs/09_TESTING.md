# Testing Strategy

## Layers
1. Unit tests
2. Service/domain tests
3. API tests
4. Integration tests
5. Scheduler/worker tests
6. Frontend tests
7. End-to-end tests
8. Security tests
9. Load/performance tests

## Critical Scenarios
- Create reminder
- Reminder fires
- Reminder snooze
- Reminder completes
- Reminder becomes missed
- Recurring reminder generates next occurrence
- Server restart does not lose reminders
- Worker retry does not duplicate notifications
- User timezone conversion
- DST transition
- User cannot access another user's task
- Delete/restore behavior
