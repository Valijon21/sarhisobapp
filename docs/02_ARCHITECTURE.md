# Architecture

## Stack
- Backend: Python 3.12+, Django REST Framework (DRF) inside the `backend/` directory, with `djangorestframework-simplejwt` for secure, sessionless API authentication.
- Database: PostgreSQL (SQLite allowed for local development only)
- Async/background: Celery + Redis for async queues
- Frontend: Vue 3 + Vite Single Page Application inside the `frontend/` directory, using Pinia and Axios.
- API: REST, versioned under /api/v1/
- Notifications: in-app + Web Push/browser notification architecture
- Voice: provider abstraction for STT/TTS; implementation can start with local/browser capabilities
- AI: provider abstraction so cloud/local models can be swapped later
- Deployment: Docker-ready, environment-based configuration
- Testing: pytest + Django/DRF test utilities, E2E strategy



## High-Level Architecture
```text
Browser
  |
  | HTTPS / REST
  v
Django + DRF
  |
  +-- Domain/Application Services
  |      +-- Task Service
  |      +-- Reminder Service
  |      +-- Habit Service
  |      +-- Notification Service
  |      +-- Search Service
  |      +-- AI Service (future)
  |
  +-- Repositories/ORM
  |
  +--> PostgreSQL
  |
  +--> Redis
          |
          +--> Celery Worker
          +--> Celery Beat / scheduler
```

## Architectural Rules
1. Business rules belong in services/domain logic, not duplicated across views.
2. API serializers validate transport input; services enforce business invariants.
3. Background jobs must be idempotent.
4. Every user-owned resource must be scoped to the authenticated user.
5. Store timestamps in UTC. The frontend automatically detects the browser timezone (via JavaScript's `Intl.DateTimeFormat().resolvedOptions().timeZone`) and synchronization is achieved:
   - Via custom header `X-Timezone` on all API requests (for context-specific, request-level parsing).
   - Synced and saved to the user's profile database model (`UserProfile.timezone`) upon login, enabling background Celery workers to schedule/format notifications correctly in the user's local timezone.
6. Do not call an external AI provider directly from random views. Use an AI provider interface.
7. Do not tightly couple notifications to one delivery channel.
8. Keep integrations behind adapters/interfaces.
9. Database migrations are mandatory for schema changes.
10. Critical behavior must have automated tests.
11. Strict Isolation of Modular Apps: Every core domain (e.g., `accounts`, `tasks`, `reminders`, `notifications`) must reside in its own Django app directory. Communication between apps must flow through defined Service layers or custom event signals. Direct cross-app imports of models are highly discouraged to prevent circular dependency issues.

## Suggested Django Apps (Strict Isolation)
```text
config/         # Core settings, WSGI/ASGI, URLs, and Celery configuration
accounts/       # User model, UserProfile, authentication, JWT tokens, and timezone preferences
tasks/          # Task lifecycle, CRUD, statuses, priorities, categories, and subtasks
reminders/      # Reminder model, recurrence rules generator, and trigger state management
notifications/  # Notification center, templates, retry logic, in-app feed, and Web Push integration
calendar/       # Calendar timeline views, Day/Week/Month, external calendar adapter interface
notes/          # Text notes, audio recording attachments, metadata indexes
analytics/      # Productivity score, completion stats, habits metrics
audit/          # Structured logging payload, system activity logs
api/            # Universal API routing wrapper, shared REST serializing configuration
common/         # Shared helpers, abstract base models, standard middleware, exception envelope
```

## Future Evolution
```text
Web / PWA / Android / iOS / Desktop
                |
             REST API
                |
             Django
                |
        PostgreSQL + Redis
                |
      AI / Calendar / Push adapters
```

## No Microservices Yet
Use a modular monolith until there is a measured operational reason to split services.
