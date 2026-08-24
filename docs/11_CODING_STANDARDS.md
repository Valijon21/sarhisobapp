# SARHISOB — Coding Standards and Code Quality

This document defines the coding standards and styling guidelines enforced throughout the development of the Sarhisob app.

## Python (Backend)
- **Style Standard**: PEP8, managed automatically by **Ruff**.
- **Line Length**: Max 120 characters limit.
- **Imports**: Sorted automatically by `isort` rules integrated inside Ruff configuration `pyproject.toml`.
- **Database Models**:
  - Inherit from `common.models.UUIDModel`.
  - Primary keys are UUIDs.
  - Delete operations are hard deletes (database cascades).

### Validation Command
Run Ruff check manually inside virtual environment:
```powershell
venv\Scripts\ruff check backend/
```
Auto-format/fix issues:
```powershell
venv\Scripts\ruff check backend/ --fix
```

---

## JavaScript/Vue (Frontend)
- **Framework**: Vue 3 SPA.
- **Linter**: **ESLint** utilizing Flat configuration styles ([eslint.config.js](file:///d:/Proyekt/sarhisob_app/frontend/eslint.config.js)).
- **Formatter**: **Prettier** with parameters: single-quotes, no trailing-commas, semi-colons off.

### Validation Command
Run lint checks manually inside `frontend/` directory:
```powershell
npm run lint
```

---

## Git Quality Guards (Pre-commit hooks)
All code commits run automated compliance validation checks using **Pre-commit**.
Install hooks to local git environment:
```powershell
venv\Scripts\pre-commit install
```
Verify files manually:
```powershell
venv\Scripts\pre-commit run --all-files
```
