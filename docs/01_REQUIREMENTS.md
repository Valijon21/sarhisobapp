# Requirements

## Functional Requirements
### Users
- Registration/login/logout
- Password reset
- Profile and timezone
- Notification preferences

### Tasks
- CRUD
- Priority: low/medium/high/urgent
- Status: pending/in_progress/completed/skipped/overdue
- Category
- Description
- Subtasks
- Optional attachments
- Due date/time
- Estimated duration

### Reminders
- One-time
- Daily/weekly/monthly/custom recurrence
- Pre-reminder
- Snooze
- Complete/skip
- Missed handling
- Timezone-aware execution
- Recovery after worker/server restart

### Notifications
- In-app notification center
- Browser notification capability
- Sound/TTS abstraction
- Notification history
- Retry/failure handling

### Habits
- Recurrence
- Completion
- Streak
- Statistics
- Reminder

### Calendar
- Day/week/month views
- Tasks/reminders on timeline
- Integration-ready external calendar abstraction

### Notes/Voice
- Text notes
- Audio recording/attachment architecture
- Secure media handling

### Search
- Global search
- Filters and sorting
- Overdue/completed/upcoming views

## Non-functional Requirements
- Secure authentication
- Authorization on every protected resource
- Timezone correctness
- Idempotent background jobs
- No duplicate reminders after retries
- Structured logging
- Database indexes for common queries
- Automated tests for critical paths
- Responsive UI
- Accessible forms and keyboard navigation
- Environment-based secrets
- Production deployment documentation
