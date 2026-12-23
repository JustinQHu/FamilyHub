# FamilyHub

FamilyHub is a platform where families add MiniApps to their Family Space. MiniApps are tools that make everyday life better together. Its catalog offers **Activity Planner**, **Sound Space**, and **Baby Sound Space**.

**Architecture**: A Cloudflare Worker serves the Vue.js SPA and proxies API requests to a FastAPI backend.

**Production Deployment**:
- 🌍 **Frontend**: Cloudflare Worker with static assets and Functions
- 🖥️ **Backend**: Vultr VPS with PostgreSQL and Nginx
- 🚀 **Automation**: Merged PRs trigger change-aware deployments, post-deployment checks, and versioned releases; see [deployment setup](DEPLOYMENT.md#automatic-production-deployment)

It supports **multi-tenant email authentication** with family management and invitations:

- **Email Registration**: Verify email with a code, set a name and password, then create or join families
- **Family Isolation**: Each Family Space and each planner instance has isolated data
- **Explore MiniApps**: Owners can add multiple named instances of each MiniApp template
- **MiniApp Access**: Owners choose all members or selected members for each MiniApp instance
- **Account Management**: Users can manage account, families, and invitations
- **Settings and Activity**: Family timezone, account preferences, in-app notifications, owner-only audit log, and planner statistics
- **Sound Space Settings**: Stored locally in browser (not synced)

## 📚 Documentation

- **[API_ENDPOINTS.md](API_ENDPOINTS.md)** – full API endpoint reference
- **[DEPLOYMENT.md](DEPLOYMENT.md)** – Cloudflare Worker, proxy, Vultr VPS, Docker and production guides

## 🏗️ Architecture

### System Design

```
┌─────────────────────────────────┐
│   Vue.js Single Page App (SPA)  │
│   Activity Planner, Sound Space │
│   Cloudflare Worker (or /static)│
└──────────────┬──────────────────┘
               │ /api (Cloudflare proxy / Vite dev proxy)
┌──────────────▼──────────────────┐
│   FastAPI Backend                │
│   - Authentication (JWT/Cookie)  │
│   - Account Management           │
│   - Planner Sync                 │
│   - MiniApp Catalog & Instances  │
└──────────────┬──────────────────┘
               │ SQL
┌──────────────▼──────────────────┐
│   Database (SQLite/PostgreSQL)   │
│   - Users, Families, Sessions    │
│   - MiniApps & Planner Data      │
└─────────────────────────────────┘
```

### Tech Stack

**Backend**: Python 3.11+, FastAPI, SQLAlchemy (SQLite / PostgreSQL), Alembic, Pydantic, Uvicorn, passlib/bcrypt (password hashing), slowapi (rate limiting), Brevo/SMTP or SendGrid (email), pytest

**Frontend**: Vue 3 (Composition API), Vite, Pinia, plain JavaScript, Web Audio API (Sound Space), Media Session API (lock-screen controls)

**Edge / Deployment**: Cloudflare Worker + Functions (SPA hosting and `/api` proxy), Docker, Nginx, PostgreSQL in production

## 📖 Using FamilyHub

### Landing & Authentication

The public landing page (`/`) introduces FamilyHub (About, MiniApps, Team, Pricing) and links to Log in and Register. The auth pages own all sign-in logic: **Register** (`/register`): email → emailed code → name and password. **Log in** (`/login`): email and password. Success opens Family Space (`/app`), where you create a family or open a MiniApp. Signed-out visits to protected pages redirect to `/login`; signed-in visits to `/login` or `/register` redirect to `/app`.

### Navigation & Profile Menu

The left nav is a collapsed icon rail that expands over the page on mouse hover or keyboard focus (always expanded as a top bar on narrow screens). It links to Family Space and Explore MiniApps. Added MiniApps appear as cards in Family Space, not in the navigation. The profile chip opens family actions, settings, notifications, language and theme controls, and the owner-only audit log.

**Terminology**: FamilyHub is the platform; Activity Planner, Sound Space, and Baby Sound Space are MiniApps. Product names stay unchanged. English uses **MiniApp/MiniApps**, and Chinese uses **迷你应用**. Internal identifiers, storage keys, models, API endpoints, and URLs retain their existing `app`/`apps` naming.

### Internationalization

The SPA supports English and Chinese (中文). Account language and theme choices are saved to the account and synced across devices; until set, the browser's existing preferences apply. Legacy mode keeps browser-local preferences. Strings live in `src/spa/services/locales/en.js` and `zh.js`, and components use `t('key', { params })` from `services/i18n.js`. To add a language, add a locale file, register it in `i18n.js`, and add it to `LANGUAGES`. Server error messages are not translated yet.

### Family Management

- Create families and invite other users by email
- New Family Spaces start empty. Owners add named MiniApp instances and choose whether all members or selected members can open each one. Owners can change access from the MiniApp card.
- Owners always have access. New members automatically receive access to MiniApps shared with all members, but not MiniApps shared with selected members. Existing MiniApps remain shared with all members after migration.
- Members with access can add, complete, and reset planner activities; only owners can edit or delete them.
- A family can add multiple instances of a template; each Activity Planner has its own isolated data
- Switch between families you are a member of
- Accept/reject family invitations
- Sound Space settings remain local to your browser (not shared)
- Owners can update the family name and IANA timezone in Settings. All members can view them and choose whether to receive family/MiniApp and planner in-app notifications.
- The profile menu shows notifications and lets recipients mark them read. Events are scoped to the active family, and notifications for a MiniApp are hidden if access is revoked. Notification preferences apply to new events.
- Owners can review a paginated audit log of membership, MiniApp access, planner, appliance, and family-settings changes. Audit records omit activity descriptions and invitation email addresses and start from deployment, not historical events.

### Application Pages

| Page | URL | Purpose |
| --- | --- | --- |
| Landing | `/` | Public intro (About, Team, Pricing) with Log in / Register entry points |
| Log in / Register | `/login`, `/register` | Authentication pages |
| Family Space | `/app` | Family setup and entry cards for added MiniApps |
| Explore MiniApps | `/store` | Browse templates and, as owner, add named MiniApp instances |
| MiniApp instance | `/apps/{id}` | Open an added MiniApp |
| Admin Metrics | `/admin` | Platform-wide metrics dashboard (platform admins only; see below) |

Direct visits and refreshes work at each URL. Existing `/planner/` and `/sleep/` links open the corresponding MiniApp when the active space has exactly one instance of that type; otherwise they return to Family Space.

The navigation's version indicator shows the release version from
[`APP_VERSION`](APP_VERSION) included in the frontend build.

### Platform Admin Metrics

The **Admin Metrics** page, accessed directly at `/admin`, aggregates data
across **all** families: overview cards (total/new/active users, total/active
families, planner completions, active sessions, pending email codes), the 10
most recent users and families, top planner items, and recent global activity.
Individual charts show total users/families over time and daily distinct
audit-log actors/families.
Time-based cards, charts, and planner rankings each have their own 7, 30,
90, or 365-day selector; **Refresh** preserves those selections. Charts use
UTC calendar days, including today so far; time-based cards and rankings use
rolling windows. Historical totals use retained records, so deletions can
understate past totals. Audit activity is not backfilled before logging began.

Access is gated by the platform-admin allowlist, **not** by family ownership
alone. Set `ADMIN_EMAILS` in `src/backend/.env` to a comma-separated list of
registered account emails (matching is case-insensitive), then restart the
backend:

```ini
ADMIN_EMAILS=admin@example.com,ops@example.com
```

Leave it empty (the default) and the dashboard is fail-closed: every signed-in
user sees "You do not have platform admin access." and the API returns `403`.
Signed-out visits redirect to `/login`. The underlying endpoints are listed in
[API_ENDPOINTS.md](API_ENDPOINTS.md#platform-admin-metrics).

### Activity Planner

- Add family activities and prevent duplicate pending entries
- Edit pending activities while preserving their completion history
- Remove activities that are no longer desired
- Spin an animated, weighted chooser that favors activities completed fewer times
- Mark the selected activity completed, view completion counts, and move activities back to the pending list
- Synchronize the planner through the FastAPI backend in real-time
- Each planner instance is isolated; members see only activities in their active Family Space and selected planner
- Open **Statistics and activity history** to see popular items, member completion counts, and paginated completions in the family's timezone. Deleting an item also deletes its completion history and removes it from these statistics.

### Sound Space

1. Choose white, pink, or brown noise, or a sound recording (rain, ocean waves, waterfall, wind, stream, fan, or music-box lullaby), and a volume. Play until stopped, set a duration from 1 to 1,440 minutes, or choose a stop time for a sleep schedule.
2. Select **Start sound** to begin playback, or **Save settings** to keep the choices on this device.
3. Volume changes made during playback are saved automatically.

Sound can continue when visiting Family Space or Explore MiniApps, or while locking the screen. Opening another MiniApp instance, switching families, logging out, or closing FamilyHub stops playback. Lock-screen media controls are available on supported devices.

**Playback diagnostics**: Off by default. To troubleshoot, enable **Playback diagnostics on this browser** under **Profile → Settings → Diagnostics** before reproducing the problem. Both sound MiniApps then retain the latest 100 observed playback and page-lifecycle events per instance, only in this browser, with no upload or audio capture. Expand **Playback diagnostics** after an unexpected stop to copy the technical log, including local time, timezone, scheduled deadline, audio-context state, and stop reason. The opt-in applies to this browser profile, including other users of that profile, and is not synced to other devices. Turning it off stops recording and hides the log but does not delete it; enable diagnostics again to view or clear saved logs. Logs survive reloads and logout until cleared or browser storage is removed. Browser suspension can delay or prevent events, so the log does not prove continuous audible playback. A deadline-reached message reports when the MiniApp checked the deadline, not necessarily when sound first went silent.

**Browser-local storage**: Settings are stored separately per Sound Space instance in the browser, not shared through the backend or cleared by logging out. Anyone using the same browser profile can access them; clearing browser storage removes them. Existing spaces' original Sound Space can read the previous device-local settings. Access is rechecked while FamilyHub is open, but revoking access cannot erase previously saved local settings or guarantee that offline playback stops immediately.

Sound recordings are bundled with the SPA and loaded when selected. Source and license credits are available in both sound MiniApps.

### Baby Sound Space

Owners can add one or more Baby Sound Space instances through Explore MiniApps, with the same member access controls as other MiniApps. Each instance has independent browser-local settings and uses the same noise and sound recordings, playback controls, and limitations as Sound Space. New instances start with a low MiniApp volume and a 30-minute timer; both are adjustable and are not guarantees of a safe sound level or duration.

Caregivers can record up to 60 seconds of their voice using the microphone, then play it on a loop, replace it, or delete it. Microphone access requires browser permission and a secure context; leaving the page or switching tabs cancels an active recording. The recording is stored in this browser's local storage database per MiniApp instance, never uploaded or synced. Anyone using the same browser profile can access it; clearing browser storage deletes it, and revoking MiniApp access cannot remotely erase it.

Keep the device away from the baby, use the lowest practical volume, and limit listening time. The MiniApp cannot measure the sound level at the baby's ears or guarantee safe sleep. Consult your pediatrician and the [AAP's guidance on noise and children](https://www.healthychildren.org/English/news/Pages/sounds-the-alarm-on-excessive-noise-and-risks-to-children.aspx).

## 🚀 Local Development

These steps run the account-based app with SQLite and the Vite proxy. Commands
assume macOS or Linux with Bash or Zsh, and start from the repository root.

### 1. Install prerequisites

- Python 3.11 or newer, with `venv` and pip
- Node.js 26 (the version in `.nvmrc`) and npm
- OpenSSL, to generate local secrets

### 2. Set up the backend

In the first terminal:

```bash
cd src/backend
test -f .env || cp .env.example .env
```

The last command leaves an existing `.env` untouched. Open `src/backend/.env`
and set `DEBUG=True`, `DATABASE_URL=sqlite:///./familyhub.db`, and
`EMAIL_PROVIDER=console`. Generate **two different** values with
`openssl rand -hex 32` and set them as `SECRET_KEY` and `BACKEND_API_KEY`.
Use secrets only for local development; never commit them or reuse production
secrets. Keep `AUTO_MIGRATE` unset or set to `True`. To use the Admin Metrics
dashboard, also set `ADMIN_EMAILS` to the email you will register with (see
[Platform Admin Metrics](#platform-admin-metrics)); it is optional and
fail-closed when empty.

Back up any existing local database first, then run:

```bash
bash setup-local.sh
```

The script creates or reuses the virtual environment, installs backend
dependencies, applies pending migrations, and checks the resulting schema
against the current models. It accepts a file-based SQLite `DATABASE_URL`;
it stops rather than silently deleting data if the schema cannot be reconciled.
It can also be run from the repository root as `bash src/backend/setup-local.sh`.

### 3. Start the backend

Still in `src/backend`, activate the virtual environment and start the server:

```bash
source venv/bin/activate
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Startup also applies pending Alembic migrations. Keep this terminal open;
registration emails and verification codes appear in its logs when the console
email provider is selected.

### 4. Set up and start the frontend

In a second terminal, from the repository root:

```bash
cd src/spa
npm ci
printf 'Local backend API key: '
read -rs BACKEND_API_KEY
printf '\n'
export BACKEND_API_KEY
export BACKEND_URL=http://127.0.0.1:8000
unset VITE_API_URL
npm run dev
```

When prompted, enter the **same local** `BACKEND_API_KEY` from the backend
`.env`; it is not shown as you type. Vite injects this key server-side when
proxying `/api`, `/docs`, `/redoc`, and `/openapi.json` to
`http://127.0.0.1:8000`. Leave `VITE_API_URL` unset, including in any existing
frontend `.env.local`, so browser requests use the same-origin proxy. Do not
prefix the backend key with `VITE_` or put it in browser code.

### 5. Verify and create a Family Space

1. Open the URL printed by Vite, normally http://localhost:5173. To verify
   connectivity, open http://localhost:5173/api/health: it should return
   `{"status":"ok"}`. API docs are available at http://localhost:5173/docs.
2. Select **Register**, enter an email address, and find the six-digit code in
   the backend terminal. Enter the code, then set a name and password.
3. Create a Family Space. It starts empty: open **Explore MiniApps**, add an Activity
   Planner or Sound Space, and open its card in Family Space. Add another named
   instance if desired.
4. (Optional) To check the Admin Metrics dashboard, register with an email
   listed in `ADMIN_EMAILS`, restart the backend so the allowlist is reloaded,
   sign in, and open http://localhost:5173/admin. A non-admin account shows
   the "no platform admin access" message instead of metrics.

If Vite chooses another port, use the URL it prints; update `FRONTEND_URL` in
the backend `.env` if testing invitation links. Stop each server with
`Ctrl+C`. For later runs, repeat steps 3–4, skipping `npm ci` unless frontend
dependencies have changed. Rerun the setup script after backend dependency or
schema changes, backing up an existing database first.

### Troubleshooting

- **Health check fails:** confirm the backend is running on port 8000 and
  Vite is running. Set `BACKEND_URL` for Vite if the backend uses another URL.
- **Invalid backend credentials or backend authentication not configured:**
  check the backend `.env`, re-enter the matching key in the frontend terminal,
  and restart both servers. Only `/api/health` bypasses the backend API key.
  `curl -i http://localhost:5173/api/account` returns `Not authenticated` when
  the key is accepted but no user is signed in; `Invalid backend credentials.`
  indicates a key mismatch.
- **Registration code missing:** ensure `EMAIL_PROVIDER=console` and check the
  backend terminal, not the browser or email inbox.
- **Migration fails:** do not delete the database. Back it up and review the
  error and [migration guidance](DEPLOYMENT.md#updates-backups-and-rollback).
  A database with soft-deleted activities from the earlier replaced revision
  requires a retention decision before it can be migrated.

## 📦 Project Structure

```
FamilyHub/
├── src/
│   ├── backend/                    # FastAPI backend
│   │   ├── app/
│   │   │   ├── api/                # auth, account, planner, planner_items, appliances, health
│   │   │   ├── models/             # SQLAlchemy models (User, Family, EmailCode, PlannerItem, ...)
│   │   │   ├── schemas/            # Pydantic request/response schemas
│   │   │   ├── crud/               # Database operations
│   │   │   ├── utils/              # auth (hashing, codes, sessions), email, rate_limit
│   │   │   ├── middleware/
│   │   │   ├── config.py           # Settings from environment
│   │   │   ├── database.py         # Engine, sessions, init_db
│   │   │   ├── depends.py          # Auth dependencies
│   │   │   └── main.py             # App setup, CORS, SPA serving
│   │   ├── migrations/             # Alembic
│   │   ├── .env.example
│   │   ├── Dockerfile, docker-compose.yml
│   │   └── setup-local.sh, setup.sh
│   │
│   └── spa/                        # Vue SPA
│       ├── pages/                  # landing/, auth/, family-space/, explore-apps/
│       │   ├── activity-planner/   # planner page and its nested UI components
│       │   └── sound-space/        # Sound Space page
│       ├── components/             # shared/ controls, shell/ profile and notifications
│       │                           # legacy planner/, appliances/, family/ components
│       ├── stores/                 # Pinia: PlannerItems, Appliances, Family, Sync
│       ├── services/               # api.js, account.js, plannerItems.js, plannerSync.js, plannerStatus.js, sleepAudio.js
│       ├── App.vue, main.js, vite.config.js   # vite.config.js holds the /api dev proxy
│       └── package.json
│
├── functions/                      # Functions compiled into the Cloudflare Worker
│   ├── _middleware.js              # Routing, security headers, proxy mode
│   └── _lib/proxy.js               # /api → FastAPI proxy (when BACKEND_URL is set)
├── tests/
│   ├── backend/                    # pytest suite
│   └── spa/                        # Node tests (proxy.test.js plus legacy tests)
├── pytest.ini, wrangler.jsonc, package.json
├── README.md, API_ENDPOINTS.md, DEPLOYMENT.md
└── docs/                           # Screenshots
```

## ⚙️ Configuration

### Environment Variables

Edit `src/backend/.env` (see [Local Development](#-local-development)):

```ini
DEBUG=True                                   # False in production (enables Secure cookies)
DATABASE_URL=sqlite:///./familyhub.db        # Production: postgresql://user:password@host/familyhub
SECRET_KEY=your-32-character-secret-key-here
BACKEND_API_KEY=your-separate-local-backend-api-key
FRONTEND_URL=http://localhost:5173
CORS_ORIGINS=["http://localhost:5173", "http://localhost:8000"]
ADMIN_EMAILS=admin@example.com   # Platform admins for /admin; comma-separated, case-insensitive. Empty = fail-closed (nobody can access /api/admin/*)

# Email: console (prints codes in the backend log), sendgrid, or smtp
EMAIL_PROVIDER=console
SMTP_HOST=smtp-relay.brevo.com
SMTP_PORT=587
SMTP_USE_TLS=True
SMTP_USER=your-brevo-smtp-login
SMTP_PASSWORD=your-brevo-smtp-key
EMAILS_FROM_EMAIL=verified-sender@example.com
```

For Brevo, set `EMAIL_PROVIDER=smtp` and use the SMTP login and SMTP key, not
an API key. Console remains the local development default.

See [.env.example](src/backend/.env.example) for all options and [DEPLOYMENT.md](DEPLOYMENT.md) for production values (including `BACKEND_URL` for the Cloudflare proxy).

The former Cloudflare D1 account and planner implementation has been removed. Existing D1 data is not automatically transferred to the FastAPI database; back it up and migrate any needed data before switching deployments.

## 🧪 Testing

### Backend Tests

From the repo root, run the tests in a temporary directory. They create and
drop tables in a fixed-name SQLite fixture database in the working directory:

```bash
REPO_ROOT="$PWD"
TEST_DIR="$(mktemp -d)"
(cd "$TEST_DIR" && "$REPO_ROOT/src/backend/venv/bin/python" -m pytest "$REPO_ROOT/tests/backend" -q)
```

The temporary directory remains available for inspection. Tests cover health,
auth, email, accounts, planners, appliances, models and the database.

### Frontend Tests

```bash
node --test tests/spa/proxy.test.js src/spa/vite-proxy.test.js
```

Some other files in `tests/spa/` are legacy tests and currently fail on missing modules/packages.

### Writing New Tests

**Backend Test Example**:

```python
def test_new_feature(client, db):
    """Test description."""
    response = client.get("/api/endpoint")
    assert response.status_code == 200
    assert "expected_key" in response.json()
```

## 📋 Database Models

The FastAPI backend includes these SQLAlchemy ORM models:

| Model | Purpose |
|-------|---------|
| `User` | Accounts (email, name, password hash) |
| `EmailCode` | Hashed 6-digit registration codes (expiry, attempt limit) |
| `EmailToken` | Legacy email-link tokens (unused by the current flow) |
| `FamilySession` | Session tokens behind the login cookie |
| `Family` | Family groups |
| `FamilyMembership` | User-to-family roles (owner/member) |
| `FamilyInvitation` | Pending family invitations |
| `FamilyApp` | Named MiniApp instance belonging to a Family Space |
| `FamilyPlanner` | Shared planner state per family |
| `PlannerItem`, `PlannerItemCompletion` | Planner items and completion history |
| `Appliance`, `FamilyAppliance` | Appliance catalog and per-family settings |

## 🔒 Security Features

- ✅ **Password Hashing**: bcrypt (passlib)
- ✅ **Rate Limiting**: Per-IP limits on auth endpoints
- ✅ **Session Management**: HTTP-only cookies (Secure when `DEBUG=False`)
- ✅ **Email Verification**: Hashed, expiring, attempt-limited 6-digit codes
- ✅ **Same-origin API access**: Browser → Cloudflare/Vite proxy → FastAPI; CORS restricts other origins
- ✅ **Dependency Injection**: Type-safe database session management
- ✅ **Environment Secrets**: All sensitive data externalized via .env

## 🛣️ Development Workflow

### Making API Changes

1. Update the Pydantic schema in `src/backend/app/schemas/__init__.py`
2. Update the SQLAlchemy model in `src/backend/app/models/__init__.py` (if needed)
3. Implement the endpoint in `src/backend/app/api/*.py`
4. Test with Swagger UI at http://localhost:5173/docs while the keyed Vite proxy is running
5. Update the Vue service in `src/spa/services/*.js`

### Database Changes

Change the SQLAlchemy models, then generate a revision against an up-to-date
local database:

```bash
cd src/backend
alembic revision --autogenerate -m "describe your change"
alembic upgrade head
```

Review and test the generated revision, including data preservation; Alembic
cannot detect every change. Local startup applies pending revisions unless
`AUTO_MIGRATE=False`. Production applies them during deployment instead.
See [deployment and migration guidance](DEPLOYMENT.md#updates-backups-and-rollback)
before changing a production schema.

## 📊 Backend Implementation Status

### ✅ Completed

- FastAPI + SQLAlchemy backend, Pydantic schemas, CORS, rate limiting, Docker config
- Auth: email-code registration (email → code → name + password) and password login with session cookies
- Accounts and families (create, invite, join), planner sync with revision control, appliances
- Planner items CRUD with completion history (Phase 3 Sprint 1)
- Family and user settings, in-app notifications, owner audit log, and per-planner statistics and activity history
- Explore MiniApps and owner-managed, family-scoped MiniApp instances
- Vue SPA integrated with the API (Pinia stores, login/register UI)
- Cloudflare Worker Functions proxy (`/api` → FastAPI) and Vite dev proxy

### 🔮 Planned

**Future ideas**:
- [ ] Advanced Appliances (categories, favorites, ratings)

## 🚦 Getting Help

### Documentation

- **API Docs**: [API_ENDPOINTS.md](API_ENDPOINTS.md) / http://localhost:5173/docs (local Swagger UI through Vite)
- **Deployment**: [DEPLOYMENT.md](DEPLOYMENT.md)
- **Troubleshooting**: see [DEPLOYMENT.md](DEPLOYMENT.md)
- **Code Structure**: See [Project Structure](#-project-structure) section
- **Database**: See [Database Models](#-database-models) section
- **Configuration**: See [Configuration](#-configuration) section

## 🤝 Contributing

- **Backend**: Follow PEP 8, use type hints, write tests
- **Frontend**: Follow Vue 3 Composition API conventions
- Ensure all tests pass before submitting PRs
- Keep documentation updated with code changes

## 📄 License

[Add license information]

## 👥 Support

For issues, questions, or feature requests, please use the GitHub issue tracker.

---

**Status**: Family settings, notifications, audit history, and planner statistics are available in account mode.
