# AI Architecture — Future

## Principle
AI is an orchestration layer, not the source of truth. Tasks/reminders remain deterministic database objects.

## Flow
```text
User text/voice
    -> Intent Parser
    -> Structured Command
    -> Validation
    -> Confirmation if needed
    -> Application Service
    -> Database
```

## Provider Abstraction
```text
AIProvider
  |- CloudProvider
  |- LocalOllamaProvider
  |- LMStudioProvider
```

## Supported Future Intents
- CREATE_TASK
- CREATE_REMINDER
- UPDATE_TASK
- RESCHEDULE_TASK
- COMPLETE_TASK
- LIST_TASKS
- SEARCH
- DAILY_PLAN
- CREATE_HABIT
- CREATE_NOTE

## Safety
AI must not silently perform destructive bulk actions. High-impact actions require confirmation.
