# FamilyHub

FamilyHub is a modern web application with two core features: **Activity Planner**, a shared activity picker, and **Sound Space**, a device-local background-noise player for focus, relaxation, and sleep.

**Architecture**: A Cloudflare Worker serves the Vue.js SPA and proxies API requests to a FastAPI backend.

**Production Deployment**:
- 🌍 **Frontend**: Cloudflare Worker with static assets and Functions
- 🖥️ **Backend**: Vultr VPS ($6/month) with PostgreSQL and Nginx
- 📊 **Total Cost**: Depends on Cloudflare usage, VPS plan, and domain

It supports **multi-tenant email authentication** with family management and invitations:

- **Email Registration**: Verify email with a code, set a name and password, then create or join families
- **Family Isolation**: Each family has isolated planner data
- **Account Management**: Users can manage account, families, and invitations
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
│   - Appliances Catalog           │
└──────────────┬──────────────────┘
               │ SQL
┌──────────────▼──────────────────┐
│   Database (SQLite/PostgreSQL)   │
│   - Users, Families, Sessions    │
│   - Planner State                │
│   - Appliances                   │
└─────────────────────────────────┘
```

### Tech Stack

**Backend**: Python 3.11+, FastAPI, SQLAlchemy (SQLite / PostgreSQL), Alembic, Pydantic, Uvicorn, passlib/bcrypt (password hashing), slowapi (rate limiting), Brevo/SMTP or SendGrid (email), pytest

**Frontend**: Vue 3 (Composition API), Vite, Pinia, plain JavaScript, Web Audio API (Sound Space), Media Session API (lock-screen controls)

**Edge / Deployment**: Cloudflare Worker + Functions (SPA hosting and `/api` proxy), Docker, Nginx, PostgreSQL in production

## 📖 Using FamilyHub

### Landing & Authentication

The public landing page (`/`) introduces FamilyHub (About, Team, Pricing) and links to Log in and Register. The auth pages own all sign-in logic: **Register** (`/register`): email → emailed code → name and password. **Log in** (`/login`): email and password. Success opens App Home (`/app`), where you create a family or open a tool. Signed-out visits to protected pages redirect to `/login`; signed-in visits to `/login` or `/register` redirect to `/app`.

### Navigation & Profile Menu

The left nav is a collapsed icon rail that expands over the page on mouse hover or keyboard focus (always expanded as a top bar on narrow screens). It has one item: the active family's name, linking to App Home, where the tool cards live. The profile chip at the top right opens a popover with account info, switch family (2+ families), create another family, invite members (family owners), a dark/light mode toggle, and Log out.

### Internationalization

The SPA supports English and Chinese (中文). Choose a language from the profile popover; the choice is saved in the browser (`familyhub-lang`) and defaults to the browser language. Strings live in `src/spa/services/locales/en.js` and `zh.js`, and components use `t('key', { params })` from `services/i18n.js`. To add a language, add a locale file, register it in `i18n.js`, and add it to `LANGUAGES`. Server error messages are not translated yet.

### Family Management

- Create families and invite other users by email
- Each family has its own Activity Planner with isolated data
- Switch between families you are a member of
- Accept/reject family invitations
- Sound Space settings remain local to your browser (not shared)

### Application Pages

| Page | URL | Purpose |
| --- | --- | --- |
| Landing | `/` | Public intro (About, Team, Pricing) with Log in / Register entry points |
| Log in / Register | `/login`, `/register` | Authentication pages |
| App Home | `/app` | Family setup and entry cards for the tools |
| Activity Planner | `/planner/` | Manage, choose, and track family activities. Protected by email login. |
| Sound Space | `/sleep/` | Play background noise for focus, relaxation, or sleep. Protected by email login. |

Direct visits and refreshes work at each URL. The Vue app handles all client-side routing.

### Activity Planner

- Add family activities and prevent duplicate pending entries
- Edit pending activities while preserving their completion history
- Remove activities that are no longer desired
- Spin an animated, weighted chooser that favors activities completed fewer times
- Mark the selected activity completed, view completion counts, and move activities back to the pending list
- Synchronize the planner through the FastAPI backend in real-time
- Each family has an isolated planner; members see only their family's activities

### Sound Space

1. Choose white, pink, or brown noise and a volume. Play until stopped, set a duration from 1 to 1,440 minutes, or choose a stop time for a sleep schedule.
2. Select **Start sound** to begin playback, or **Save settings** to keep the choices on this device.
3. Volume changes made during playback are saved automatically.

Sound can continue while switching between pages in FamilyHub, locking the screen, or switching families. It stops when you log out or close the app. Lock-screen media controls are available on supported devices.

**Browser-local storage**: Settings are stored in the browser's local storage, not shared through the planner backend or cleared by logging out. Anyone using the same browser profile can access them; clearing browser storage removes them.

## 🚀 Local Development

### Prerequisites

- **Backend**: Python 3.11+ and pip
- **Frontend**: Node.js 18+ and npm
- **Database**: SQLite (included with Python) or PostgreSQL

### Setup & Run

```bash
# Backend (terminal 1)
cd src/backend
bash setup-local.sh        # creates .env, venv, installs deps, initializes SQLite (familyhub.db)
# Set BACKEND_API_KEY in .env to a random value from: openssl rand -hex 32
source venv/bin/activate
uvicorn app.main:app --reload

# Frontend (terminal 2)
cd src/spa
npm install                # first time only
read -rs BACKEND_API_KEY   # enter the same key used in the backend .env
export BACKEND_API_KEY
npm run dev
```

- Backend: http://localhost:8000 (`/api/health` is public)
- Frontend: http://localhost:5173
- Local interactive API docs: http://localhost:5173/docs (through Vite)

The backend rejects every other HTTP path without `X-FamilyHub-API-Key`;
the Vite server adds it without sending it to the browser. Do not prefix the
key with `VITE_`, commit it, or reuse the production key locally. Direct API
clients must send the header themselves.

In development `EMAIL_PROVIDER=console` prints the registration verification code in the backend log.

### Frontend-Backend Communication

- **Frontend** (Vite dev server): http://localhost:5173 (or 5174 if the port is taken)
- **Backend** (FastAPI): http://localhost:8000

1. **Frontend**: the Vite dev server proxies `/api` → `http://localhost:8000` (`src/spa/vite.config.js`), adding `BACKEND_API_KEY` server-side. Leave `VITE_API_URL` unset (override the proxy target with `BACKEND_URL`).
2. **Backend**: CORS origins are set in `src/backend/app/config.py`:
   ```python
   CORS_ORIGINS = [
       "http://localhost:5173",
       "http://localhost:5174",  # For port conflicts
       "http://localhost:8000",
   ]
   ```

### Database

**Type**: SQLite (file-based) · **Location**: `src/backend/familyhub.db` · **Setup**: automatic (setup script) · **Tables**: 12 (one per model below)

```bash
cd src/backend

# Reset: delete the file (recreated on server start)
rm familyhub.db

# Or reinitialize
source venv/bin/activate
python -c "from app.database import init_db; from app import models; init_db()"

# Inspect
sqlite3 familyhub.db ".tables"
```

### Common Commands

```bash
src/backend/venv/bin/python -m pytest tests/backend -q   # backend tests (repo root)

cd src/backend && source venv/bin/activate
uvicorn app.main:app --reload --port 8000                # backend dev server

# In a separate terminal, export the matching BACKEND_API_KEY first:
cd src/spa && npm run dev                                # frontend dev server
```

### Troubleshooting

- **Port already in use**: the frontend tries the next port. For the backend: `uvicorn app.main:app --port 8001`
- **Frontend can't connect**: check `curl http://localhost:8000/api/health`
- **Virtual environment error**: run `bash setup-local.sh`, or `rm -rf venv && python -m venv venv`
- **Database locked**: close other processes using it, or `rm familyhub.db` and reinitialize

---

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
│       ├── pages/                  # LandingPage, AuthPage, AppHome, PlannerPage, SleepPage
│       ├── components/             # planner/, appliances/, family/, ToastNotifications, AccountPanel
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

Edit `src/backend/.env` (created from `.env.example` by `setup-local.sh`):

```ini
DEBUG=True                                   # False in production (enables Secure cookies)
DATABASE_URL=sqlite:///./familyhub.db        # Production: postgresql://user:password@host/familyhub
SECRET_KEY=your-32-character-secret-key-here
FRONTEND_URL=http://localhost:5173
CORS_ORIGINS=["http://localhost:5173", "http://localhost:8000"]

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

Run from the repo root (`pytest.ini` points at `tests/`):

```bash
src/backend/venv/bin/python -m pytest tests/backend -q
```

Covers health, auth (register, login, logout), email providers, account, planner, planner items, appliances, models and database. Tests use a file-based SQLite database.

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

See [Local Development](#-local-development) for setup.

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
- Vue SPA integrated with the API (Pinia stores, login/register UI)
- Cloudflare Worker Functions proxy (`/api` → FastAPI) and Vite dev proxy

### 🔮 Planned

**Phase 3 Sprint 2-6** (remaining sprints):
- [ ] Statistics & Activity History (most popular items, activity feed, member stats)
- [ ] Advanced Appliances (categories, favorites, ratings)
- [ ] RBAC Enhancement (Owner/Manager/Member/Viewer roles)
- [ ] Audit Logging (track significant actions)
- [ ] Family & User Settings (preferences, notifications)

## 🚦 Getting Help

### Documentation

- **API Docs**: [API_ENDPOINTS.md](API_ENDPOINTS.md) / http://localhost:5173/docs (local Swagger UI through Vite)
- **Deployment**: [DEPLOYMENT.md](DEPLOYMENT.md)
- **Troubleshooting**: see [Local Development](#-local-development)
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

**Status**: Phase 3 Sprint 1 complete. Backend: 24 route handlers, 82 passing tests (2 known appliance test failures).  
**Next**: Phase 3 Sprint 2 (Statistics & Activity History)
