# API Specification

## Version
`/api/v1/`

## Conventions
- JSON request/response
- ISO 8601 timestamps
- UTC timestamps in transport
- Authenticated endpoints require authentication
- Consistent error envelope
- Pagination for collections
- Filtering/sorting documented per endpoint

## Resource Groups
### Auth
- POST /auth/register/
- POST /auth/login/
- POST /auth/logout/
- POST /auth/password-reset/

### Tasks
- GET /tasks/
- POST /tasks/
- GET /tasks/{id}/
- PATCH /tasks/{id}/
- DELETE /tasks/{id}/
- POST /tasks/{id}/complete/
- POST /tasks/{id}/skip/

### Reminders
- GET /reminders/
- POST /reminders/
- GET /reminders/{id}/
- PATCH /reminders/{id}/
- DELETE /reminders/{id}/
- POST /reminders/{id}/snooze/
- POST /reminders/{id}/complete/

### Habits
- GET /habits/
- POST /habits/
- PATCH /habits/{id}/
- DELETE /habits/{id}/
- POST /habits/{id}/complete/

### Notifications
- GET /notifications/
- POST /notifications/{id}/read/
- POST /notifications/read-all/

### Dashboard
- GET /dashboard/today/
- GET /dashboard/upcoming/

## Error Format
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Human-readable message",
    "details": {}
  }
}
```

## API Rules
- Never trust client-supplied owner IDs.
- Object access must be user-scoped.
- Use idempotency where repeated requests could create duplicate side effects.
