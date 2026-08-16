# NOVA — Personal Productivity & Reminder Assistant — Project Vision

## Product Goal
Build a production-oriented web application that helps users remember, plan, execute, and review everyday responsibilities. The first release is web-only, but the backend/API and domain model must be designed so Android, iOS, desktop, PWA, and AI integrations can be added later without rewriting the core.

## Core Problem
People forget time-sensitive and recurring responsibilities: medicines, meetings, study, work, calls, household tasks, habits, deadlines, and personal plans.

## Product Promise
The system should reliably answer:
1. What do I need to do?
2. When do I need to do it?
3. How should I be reminded?
4. Did I complete it?
5. What did I miss?
6. What should I focus on next?

## V1 Scope
- Authentication and user profile
- Tasks, subtasks, categories, priorities and statuses
- One-time and recurring reminders
- Timezone-aware scheduling
- Snooze, skip, complete and missed states
- In-app notifications
- Browser/Web Push architecture
- Dashboard, calendar and task views
- Habits and streaks
- Notes and optional audio attachments
- Search, filters and activity history
- Statistics
- Responsive web UI
- REST API
- Automated tests
- Production-ready security baseline

## Later Scope
- Natural-language task/reminder creation
- STT/TTS and voice commands
- AI planning and assistant memory
- Google/Outlook calendar integrations
- Mobile apps
- PWA
- Multi-device synchronization
- Advanced automation/integrations

## Non-Goals for V1
- Full autonomous AI agent
- Medical decision-making
- Complex enterprise workflow management
- Social network features
- Payment/subscription system unless separately specified

## Product Principles
- Reliability over novelty
- Explicit user control
- Privacy by design
- Offline-tolerant core behavior where practical
- API-first domain boundaries
- Testable business logic
- Small, composable services
- No premature microservices
