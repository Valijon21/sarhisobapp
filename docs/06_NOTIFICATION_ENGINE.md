# Notification Engine

## Goal
Deliver reminders reliably and exactly once per intended occurrence from the user's perspective.

## Pipeline
```text
Reminder
  -> Scheduler
  -> Due job
  -> Delivery service
  -> Notification record
  -> Browser/in-app channel
  -> User action
  -> Completion/snooze/missed
```

## Reliability Rules
- Jobs are idempotent.
- A retry must not create duplicate logical notifications.
- Scheduler recovery must reconstruct pending jobs from database state.
- A reminder occurrence has a unique identity.
- Delivery failures are recorded.
- User timezone is respected.
- DST transitions must be tested.

## Example
A daily 21:00 reminder creates one occurrence per date/timezone. If a worker restarts at 20:59, the 21:00 occurrence must still be delivered.

## Medical Disclaimer
The product can remind users about self-defined schedules, but it must not provide medical dosing advice or change medical instructions autonomously.
