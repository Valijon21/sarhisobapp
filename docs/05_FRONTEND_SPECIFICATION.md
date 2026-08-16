# Frontend Specification

## Main Routes
- /login
- /register
- /dashboard
- /tasks
- /tasks/{id}
- /reminders
- /calendar
- /habits
- /notes
- /notifications
- /settings

## Dashboard
Show:
- greeting
- current date/time
- today's tasks
- next reminder
- overdue tasks
- priority tasks
- habit progress
- quick-create controls

## UX Rules
- Responsive desktop/tablet/mobile web
- Clear primary action
- Visible task state
- Accessible labels
- Keyboard navigation
- Loading, empty and error states
- Confirmation for destructive operations
- Do not hide critical reminder status behind animations

## Component Philosophy
Prefer reusable components:
- TaskCard
- TaskForm
- ReminderForm
- CalendarGrid
- NotificationPanel
- Modal
- Toast
- EmptyState
- Pagination
- FilterBar

## Visual Quality
The UI should feel like a real productivity product: consistent spacing, typography, hierarchy, responsive layout, predictable interaction, and clear status indicators.
