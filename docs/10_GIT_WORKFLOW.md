# SARHISOB — Git Workflow Guidelines

We follow the **GitHub Flow** branching model. This ensures a simple, fast, and agile development lifecycle.

## 1. Branching Strategy
- **Main Branch (`main`)**:
  - The single source of truth.
  - Code on `main` is always stable and ready for deployment.
  - Direct commits to `main` are strictly forbidden.
- **Topic Branches (`feature/*`, `bugfix/*`, `hotfix/*`)**:
  - All development takes place on temporary branches.
  - Branch naming convention:
    - New features: `feature/TASK_ID-short-description` (e.g. `feature/TASK-012-user-registration`)
    - Bug fixes: `bugfix/TASK_ID-short-description` (e.g. `bugfix/TASK-204-fix-jwt-rotation`)
    - Quick hotfixes: `hotfix/short-description` (e.g. `hotfix/remove-broken-api-endpoint`)

## 2. Development Workflow
1. **Pull Latest**: Always start by checking out the latest `main` branch and pulling updates:
   ```bash
   git checkout main
   git pull origin main
   ```
2. **Create Branch**: Create and checkout your feature branch:
   ```bash
   git checkout -b feature/TASK-012-user-registration
   ```
3. **Write Code**: Implement your changes and write unit tests.
4. **Pre-commit Scan**: Verify formatting and linter checks pass before committing code. (The pre-commit hooks run automatically on `git commit`).
5. **Commit**: Keep commits small, logical, and descriptive.
6. **Push Branch**: Push your topic branch to the remote repository:
   ```bash
   git push origin feature/TASK-012-user-registration
   ```
7. **Create Pull Request**: Create a PR to merge into `main`. The PR must follow our template format.
8. **Rebase & Merge**: Once approved and CI/CD checks pass, use the **Rebase and Merge** or **Squash and Merge** strategy to maintain a clean history.
