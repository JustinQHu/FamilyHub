# FamilyHub Agent Guide

## Project context
- FamilyHub is a multi-tenant platform for family MiniApps. A new Family Space
  starts empty; owners can add multiple named instances of a template and choose
  member access. Preserve family and MiniApp isolation in every data path.
- User-facing terminology is MiniApps / 迷你应用 and Explore MiniApps. Keep
  product names and existing internal `app` identifiers, URLs, APIs, and
  storage keys unchanged unless explicitly requested.
- `src/spa/`: Vue 3, Vite, Pinia; pages, shared components, services, stores,
  and English/Chinese locales. Update both locales for user-facing text.
- `src/backend/app/`: FastAPI, SQLAlchemy, Pydantic; `api/`, `models/`,
  `depends.py`, and `config.py`. Alembic migrations are in `src/backend/migrations/`.
  Local development uses SQLite; production uses PostgreSQL.
- `functions/` contains the Cloudflare Worker middleware and backend proxy;
  `tests/backend/`, `tests/spa/`, and `tests/deployment/` contain tests.
  See `README.md`, `API_ENDPOINTS.md`, and `DEPLOYMENT.md` for details.
- Browser API calls go through the Worker or Vite proxy. The backend API key
  stays server-side; never expose keys, session cookies, or `.env` contents.
  Platform-admin metrics additionally require an `ADMIN_EMAILS` allowlist;
  family ownership alone is not platform-admin access.

## Working style
- Read the task and relevant code before editing. Check `git status --short`;
  preserve unrelated user changes. Follow existing patterns and make the
  smallest complete change, including directly affected tests and docs.
- Prefer targeted `pi-fff` searches (`fffind`, `ffgrep`, or their available
  equivalents), pi-lens symbol/navigation tools, and small line ranges. Search
  the repo before adding logic; do not dump large files or tool output.
- Keep context and responses concise. Avoid unnecessary repeated searches,
  prompt churn, and speculative work; `pi-cache-optimizer` is best-effort,
  not a reason to omit necessary context or verification.
- Use `pi-web-access` only for current external documentation or facts not in
  the repo. Never send secrets, private data, or repository code to external
  services without permission.
- Ask for a decision when requirements or destructive actions are ambiguous.
  Do not install dependencies, change configuration, deploy, commit, or modify
  unrelated files unless required or requested.

## Local Pi and macOS
- The intended setup is Pi with Muse Glimmer 1.5 (30B) via LM Studio on an
  Apple Silicon Mac with 48 GB memory. Keep work bounded and avoid concurrent
  model-heavy jobs; do not change model or provider settings automatically.
- Respect `pi-sandbox` permissions and `pi-lens` build guards. Do not bypass
  blocked commands; explain the blocker and request the needed access.
- Assume long-running servers and watchers are managed externally. If one must
  start or restart, provide the exact command for a separate Terminal tab;
  do not launch background daemons. Do not use `setsid` on macOS.
- Inspect a port with `lsof -nP -iTCP:<port> -sTCP:LISTEN`. Do not kill an
  existing process without the user's approval; identify its PID first.
- If a multi-file edit goes wrong, stop and tell the user rather than stacking
  speculative undo edits. `pi-rewind-hook` restores checkpoints through Pi's
  `/tree` or `/fork`; let the user choose whether to restore files.

## Validation
- After edits, address pi-lens blocking diagnostics; use `lens_diagnostics`
  when more detail is needed. Report unavailable tools or unresolved failures.
- Run the narrowest relevant tests first; expand when appropriate. For backend
  tests, use a fresh temporary working directory: the fixtures create and drop
  tables in a fixed-name SQLite database in the current directory. From the
  repo root, replace the test path below with the relevant file:

  ```bash
  REPO_ROOT="$PWD"
  TEST_DIR="$(mktemp -d)"
  (cd "$TEST_DIR" && "$REPO_ROOT/src/backend/venv/bin/python" -m pytest "$REPO_ROOT/tests/backend" -q)
  ```

- Frontend/proxy tests: `node --test tests/spa/proxy.test.js src/spa/vite-proxy.test.js`.
  Deployment tests: `node --test 'tests/deployment/*.test.mjs'`.
  Some other `tests/spa/` files are legacy and have unresolved imports; report
  actual failures rather than silently ignoring them. `npm run build` builds
  the SPA; run it when appropriate and allowed by the build guard.
- Never claim success without checking results. Summarize changes, tests run,
  and remaining failures or limitations.

## Subagents
- Delegate only when useful, sequentially: one subagent at a time avoids
  queueing concurrent requests on the local LM Studio server. Give each a
  bounded task, relevant paths, constraints, and expected output.
- Use `scout` for substantial code discovery, `worker` for bounded edits, and
  `reviewer` for read-only review. Do small, obvious tasks directly.
- The packaged reviewer cannot run shell commands. Supply the relevant diff
  and task context; for committed changes, supply the commit diff explicitly.
  Review reported findings and run necessary tests in the main session.
