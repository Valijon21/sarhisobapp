# SARHISOB — Testing Strategy

This document outlines the testing strategy for the Sarhisob Personal Productivity & Reminder Assistant.

## 1. Backend Testing (Django & DRF)
We use Django's native testing framework (unittest-based) for testing backend models, managers, API views, and middlewares.

- **Location**: App-level `tests.py` or a `tests/` module directory.
- **Pattern**: Arrange-Act-Assert (AAA) pattern.
- **Database**: Django automatically isolates tests by running them against an in-memory or separate lightweight database (`db.sqlite3` during local test runs).

### Execution Commands
Run all backend tests:
```powershell
venv\Scripts\python backend/manage.py test common accounts
```
Run a specific app's tests:
```powershell
venv\Scripts\python backend/manage.py test accounts
```

---

## 2. Frontend Testing (Vue 3)
We use a two-tiered testing approach for the Vue.js frontend application.

### Tier 1: Unit & Component Testing (Vitest)
Used for testing independent helper logic, state stores (Pinia), and individual UI components (rendering, event emissions, prop bindings).
- **Tool**: [Vitest](https://vitest.dev/)
- **Command**:
  ```bash
  npm run test:unit
  ```

### Tier 2: End-to-End (E2E) Testing (Playwright)
Used for testing complete user flows (e.g. login, task creation, reminder triggers) by controlling a real headless browser.
- **Tool**: [Playwright](https://playwright.dev/)
- **Command**:
  ```bash
  npx playwright test
  ```
