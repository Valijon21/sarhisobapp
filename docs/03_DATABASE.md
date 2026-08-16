# Database Design

## Core Entities
- User
- UserProfile
- NotificationPreference
- Category
- Task
- Subtask
- Reminder
- RecurrenceRule
- Notification
- Habit
- HabitCompletion
- Note
- MediaAsset
- CalendarEvent
- AuditLog
- ActivityEvent

## Key Relationships
```text
User 1---N Task
Task 1---N Subtask
Task 1---N Reminder
Reminder N---1 RecurrenceRule
User 1---N Habit
Habit 1---N HabitCompletion
User 1---N Note
User 1---N Notification
User 1---N AuditLog
```

## Data Rules
- Primary keys MUST use UUIDs for all models (inherited from `UUIDModel`).
- Strictly apply a hard-delete strategy; soft deletions are not used.
- All user-owned rows must have a user/owner relation.
- Store timestamps in UTC.
- Store timezone as IANA timezone string on the user profile.
- Use database constraints for uniqueness and valid state combinations.
- Index user_id + due_at/status for task/reminder queries.
- Never store raw passwords.
- Media metadata must not expose filesystem internals.

## Reminder State Machine
```text
SCHEDULED
  -> TRIGGERED
  -> COMPLETED

SCHEDULED
  -> TRIGGERED
  -> SNOOZED
  -> TRIGGERED

SCHEDULED
  -> TRIGGERED
  -> MISSED

SCHEDULED
  -> CANCELLED
```

## Migration Policy
Every schema change requires:
1. migration
2. tests
3. backwards-compatibility review
4. rollback consideration
