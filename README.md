# FamilyHub

FamilyHub is a modern web application with two core features: **Activity Planner**, a shared activity picker, and **Sound Space**, a device-local background-noise player for focus, relaxation, and sleep.

**Architecture**: FastAPI backend + Vue.js SPA, moving away from Cloudflare Workers to a more scalable, traditional backend approach.

**Production Deployment**:
- 🌍 **Frontend**: Cloudflare Pages (free global CDN)
- 🖥️ **Backend**: Vultr VPS ($6/month) with PostgreSQL and Nginx
- 📊 **Total Cost**: ~$7/month (includes SSL, all services)

It supports **multi-tenant email authentication** with family management and invitations:

- **Email Registration**: Create account and join/create families
- **Family Isolation**: Each family has isolated planner data
- **Account Management**: Users can manage account, families, and invitations
- **Sound Space Settings**: Stored locally in browser (not synced)

## 🏗️ Architecture

### System Design

```
┌─────────────────────────────────┐
│   Vue.js Single Page App (SPA)  │
│   Activity Planner, Sound Space │
│   Served from FastAPI /static   │
└──────────────┬──────────────────┘
               │ HTTP API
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

**Backend**:
- Python 3.11+
- FastAPI (modern async web framework)
- SQLAlchemy (ORM with SQLite/PostgreSQL support)
- Pydantic (type-safe request/response validation)
- Uvicorn (ASGI server)
- pytest (testing)
- bcrypt (password hashing)

**Frontend**:
- Vue 3 (Composition API)
- Vite (build tool)
- Pinia (state management)
- TypeScript (type safety)
- Web Audio API (Sound Space)
- Media Session API (lock-screen controls)

**Deployment**:
- Docker (containerization)
- SQLite (local dev, single-file database)
- PostgreSQL (production)

### SPA State Management & Components ✅

The Vue SPA uses **Pinia** for reactive state management with a layered architecture:

**State Stores** (Pinia):
- **PlannerItemsStore**: Manages planner items with CRUD operations and computed filters (pending, completed)
- **AppliancesStore**: Manages appliances catalog and user favorites with category grouping
- **FamilyStore**: Manages family data and member operations
- **SyncStore**: Global sync status, loading states, and toast notification queue

**API Services Layer**:
- **api.js**: Centralized HTTP client with error handling, retry logic, and auth flow
- **plannerItems.js**: API wrapper functions (11 operations: CRUD, search, filter, stats)
- **appliances.js**: Appliance service functions (7 operations: list, toggle, favorites, search)

**Vue Components**:
- **Planner**: PlannerItemCreate (form), PlannerItemCard (display), PlannerItemList (filtered list)
- **Appliances**: AppliancesList (grid), ApplianceCard (individual)
- **Family**: FamilyMembers (display), InviteForm (email invitations)
- **Global**: ToastNotifications (app-wide notification system)

**Key Architecture Patterns**:
- Composition API with `<script setup>` syntax
- Three-tier error handling: API → Store → Component
- Global loading state via SyncStore.withLoading()
- Mobile-responsive design (breakpoint at 650px)
- Auto-dismiss toast notifications (3-5 seconds)


## 📡 API Endpoints

### Authentication & Account
- `POST /api/auth/register/start` - Register step 1: email a 6-digit code (409 if the account already exists)
- `POST /api/auth/register/verify` - Register step 2: check the code
- `POST /api/auth/register` - Register step 3: code + name + password → creates the account and session
- `POST /api/auth/login` - Existing users: email + password → session cookie
- `GET /api/account` - Get user account & active family
- `POST /api/account/create-family` - Create new family
- `POST /api/account/invite-member` - Invite user to family
- `POST /api/account/join-family` - Accept family invitation

### Planner
- `GET /api/planner` - Get current planner state
- `PUT /api/planner` - Update planner state (with revision control)

### Planner Items (Advanced) ✅ NEW
- `POST /api/planner/items` - Create item
- `GET /api/planner/items` - List items (filter: status=pending/completed)
- `GET /api/planner/items/{id}` - Get item + completion history
- `PUT /api/planner/items/{id}` - Update item metadata
- `POST /api/planner/items/{id}/complete` - Mark complete
- `POST /api/planner/items/{id}/reset` - Reset to pending
- `DELETE /api/planner/items/{id}` - Delete item

### Appliances
- `GET /api/appliances` - Get appliance catalog
- `GET /api/family/appliances` - Get family's enabled appliances
- `POST /api/appliances/toggle` - Enable/disable appliance

**All endpoints require authentication** (email-based session cookie)  
**Interactive API Docs**: http://localhost:8000/docs

## 📖 Using FamilyHub

### Home Page & Authentication

Visit the home page to sign in with email or register. After confirming your email link, create a family or join an invited one.

### Family Management

- Create families and invite other users by email
- Each family has its own Activity Planner with isolated data
- Switch between families you are a member of
- Accept/reject family invitations
- Sound Space settings remain local to your browser (not shared)

### Application Pages

| Page | URL | Purpose |
| --- | --- | --- |
| Home / Login | `/` | Registration, sign-in, and family selection |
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

## 🚀 Quick Start

### Prerequisites

- **Backend**: Python 3.11+ and pip
- **Frontend**: Node.js 18+ and npm
- **Database**: SQLite (included with Python) or PostgreSQL

### Quick Local Setup (Recommended)

For the fastest local setup with SQLite:

```bash
# Backend setup
cd src/backend
bash setup-local.sh

# This automatically:
# - Creates .env file from .env.example
# - Creates virtual environment
# - Installs dependencies
# - Initializes SQLite database (familyhub.db)

# Start backend
source venv/bin/activate
uvicorn app.main:app --reload
```

✅ Backend running at: http://localhost:8000
✅ API Docs: http://localhost:8000/docs

In another terminal:

```bash
# Frontend setup and start
cd src/spa
npm install  # only needed first time
npm run dev
```

✅ Frontend running at: http://localhost:5173

### Local Development Guide

#### Frontend-Backend Communication

The frontend and backend run on different ports during local development:

- **Frontend** (Vite dev server): http://localhost:5173 or 5174
- **Backend** (FastAPI): http://localhost:8000

This is configured in:

1. **Frontend**: the Vite dev server proxies `/api` → `http://localhost:8000` (`src/spa/vite.config.js`), so the browser only talks to its own origin, exactly like the Cloudflare proxy. Leave `VITE_API_URL` unset (override the proxy target with `BACKEND_URL`).

   In development `EMAIL_PROVIDER=console` prints the registration verification code in the backend log.

2. **Backend**: `src/backend/app/config.py`
   ```python
   CORS_ORIGINS = [
       "http://localhost:5173",
       "http://localhost:5174",  # For port conflicts
       "http://localhost:8000",
   ]
   ```

#### Database

**Type**: SQLite (file-based)  
**Location**: `src/backend/familyhub.db`  
**Setup**: Automatic (created by setup script)  
**Tables**: 8 tables for multi-tenant architecture

**Reset Database**:
```bash
cd src/backend

# Option 1: Delete the database file (recreates on server start)
rm familyhub.db

# Option 2: Reinitialize database
source venv/bin/activate
python -c "from app.database import init_db; from app import models; init_db()"

# Option 3: Inspect with sqlite3
sqlite3 familyhub.db ".tables"
```

#### Troubleshooting

**Port already in use**: Frontend auto-tries next port. For backend: `uvicorn app.main:app --port 8001`  
**Frontend can't connect**: Check backend health with `curl http://localhost:8000/api/health`  
**Virtual environment error**: Run `bash setup-local.sh` to auto-fix or manually `rm -rf venv && python -m venv venv`  
**Database locked**: Close other terminals accessing it, or `rm familyhub.db` and reinitialize  

#### Common Commands

```bash
# Backend tests & development
cd src/backend && source venv/bin/activate
pytest                    # Run tests
pytest -v                # Verbose output
uvicorn app.main:app --reload --port 8000

# Frontend development
cd src/spa && npm run dev

# Database inspection
sqlite3 familyhub.db ".tables"
```



---## 📦 Project Structure

```
FamilyHub/
├── src/
│   ├── backend/                     # Python FastAPI backend
│   │   ├── app/
│   │   │   ├── models/             # SQLAlchemy ORM models
│   │   │   │   ├── user.py
│   │   │   │   └── family.py
│   │   │   ├── schemas/            # Pydantic request/response schemas
│   │   │   │   ├── auth.py
│   │   │   │   └── __init__.py
│   │   │   ├── crud/               # Database CRUD operations
│   │   │   │   └── __init__.py
│   │   │   ├── api/                # API endpoints
│   │   │   │   ├── health.py       # GET /api/health
│   │   │   │   ├── auth.py         # POST /api/auth/*
│   │   │   │   ├── account.py      # GET/POST /api/account
│   │   │   │   ├── planner.py      # GET/PUT /api/planner
│   │   │   │   └── appliances.py   # GET/POST /api/family/appliances/*
│   │   │   ├── utils/
│   │   │   │   ├── auth.py         # Token, JWT, hashing utilities
│   │   │   │   ├── email.py        # Email sending
│   │   │   │   └── rate_limit.py   # Rate limiting
│   │   │   ├── middleware/         # Middleware (CORS, auth, etc.)
│   │   │   ├── config.py           # Configuration & environment settings
│   │   │   ├── database.py         # SQLAlchemy setup & session management
│   │   │   └── main.py             # FastAPI app initialization & SPA routing
│   │   ├── tests/                  # pytest tests (ready for implementation)
│   │   ├── migrations/             # Database migrations (future)
│   │   ├── requirements.txt         # Python dependencies
│   │   ├── .env.example             # Environment configuration template
│   │   ├── Dockerfile               # Production Docker image
│   │   ├── docker-compose.yml       # Local development with PostgreSQL
│   │   ├── setup.sh                 # Quick setup script
│   │   └── venv/                    # Virtual environment (git ignored)
│   │
│   └── spa/                         # Vue.js frontend (Single Page App)
│       ├── pages/
│       │   ├── HomePage.vue        # Login/registration
│       │   ├── PlannerPageNew.vue  # Activity Planner with CRUD components
│       │   └── SleepPage.vue       # Sound Space
│       ├── components/
│       │   ├── planner/            # Planner item components ✅ NEW
│       │   │   ├── PlannerItemCreate.vue    # Add new item form
│       │   │   ├── PlannerItemCard.vue      # Display & edit item
│       │   │   └── PlannerItemList.vue      # List filtered items
│       │   ├── appliances/         # Appliance management ✅ NEW
│       │   │   ├── AppliancesList.vue       # Grid with search/filter
│       │   │   └── ApplianceCard.vue        # Individual appliance
│       │   ├── family/             # Family management ✅ NEW
│       │   │   ├── FamilyMembers.vue        # Member list
│       │   │   └── InviteForm.vue           # Email invitations
│       │   ├── ToastNotifications.vue       # Global notifications ✅ NEW
│       │   ├── TodoList.vue        # (Legacy)
│       │   ├── TodoListItem.vue    # (Legacy)
│       │   ├── Spinner.vue         # (Legacy)
│       │   ├── CompletedList.vue   # (Legacy)
│       │   ├── AccountPanel.vue
│       │   └── icons/
│       ├── stores/                 # Pinia state management
│       │   ├── PlannerItemsStore.js  # Planner items CRUD ✅ NEW
│       │   ├── AppliancesStore.js    # Appliances & favorites ✅ NEW
│       │   ├── FamilyStore.js        # Family operations ✅ NEW
│       │   ├── SyncStore.js          # Global sync state ✅ NEW
│       │   ├── TodoList.js           # (Legacy)
│       │   ├── SpinList.js           # (Legacy)
│       │   └── CompletedList.js      # (Legacy)
│       ├── services/               # API client & wrapper functions
│       │   ├── api.js              # Base HTTP client ✅ NEW
│       │   ├── plannerItems.js     # Planner API (11 functions) ✅ NEW
│       │   ├── appliances.js       # Appliance API (7 functions) ✅ NEW
│       │   ├── account.js
│       │   ├── plannerSync.js
│       │   └── sleepAudio.js
│       ├── assets/                 # Static styles and images
│       │   ├── main.css
│       │   └── base.css
│       ├── App.vue                 # App shell (updated with store init) ✅
│       ├── main.js                 # Vue app bootstrap
│       ├── index.html              # HTML entry point
│       ├── vite.config.js          # Vite build configuration
│       ├── jsconfig.json           # JS configuration
│       ├── package.json            # SPA dependencies
│       ├── package-lock.json       # Dependency lock file
│       └── node_modules/           # Dependencies (git ignored)
│
├── migrations/                      # Legacy migrations (to be refactored)
├── public/                          # Legacy static files (to be refactored)
├── docs/                            # Documentation
├── .github/                         # GitHub workflows and config
├── package.json                     # Root package.json (wrapper scripts)
├── README.md                        # This file
├── VULTR_DEPLOYMENT_GUIDE.md       # Deployment guide (not committed)
├── .gitignore                       # Git ignore rules
└── .git/                            # Git repository

## 🔌 API Endpoints

### Health Check

- `GET /api/health` - System health status

### Authentication

- `POST /api/auth/register/start`, `/register/verify`, `/register` - Email code → name + password → account
- `POST /api/auth/login` - Email + password → session
- `POST /api/auth/logout` - Clear session

### Account & Family Management

- `GET /api/account` - Get current user and families
- `POST /api/account` - Create family, manage account actions

### Planner

- `GET /api/planner` - Get family planner state
- `PUT /api/planner` - Update family planner state (with revision control)

### Appliances

- `GET /api/appliances` - List all available appliances
- `GET /api/family/appliances` - Get family's enabled appliances
- `POST /api/family/appliances/{id}/toggle` - Toggle appliance status

Auto-generated API documentation available at http://localhost:8000/docs

## ⚙️ Configuration

### Environment Variables

Edit `backend/.env` to configure:

```ini
# Debug mode (development only)
DEBUG=True

# Database URL
# Local development: sqlite:///./familyhub.db
# Production: postgresql://user:password@hostname/familyhub
DATABASE_URL=sqlite:///./familyhub.db

# Security
SECRET_KEY=your-32-character-secret-key-here

# Email configuration (for account verification and invitations)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-app-password
EMAILS_FROM_EMAIL=noreply@familyhub.local

# Frontend configuration
FRONTEND_URL=http://localhost:5173
```

**Database Selection**:
- **Local Development**: Use `sqlite:///./familyhub.db` (file-based, no setup needed)
- **Production**: Use `postgresql://user:password@hostname/familyhub` (see [Production Deployment](#-production-build--deployment))

## 🏭 Production Build & Deployment

### Build Frontend

```bash
cd src/spa
npm run build
```

The compiled SPA will be in `src/spa/dist/`.

### Production Deployment

FamilyHub uses a **split deployment architecture** for optimal performance and cost:

#### **Frontend (Vue SPA) → Cloudflare Pages**

The Vue SPA is deployed to **Cloudflare Pages** (free tier):

```bash
# Build Vue app
cd src/spa
npm run build

# Install Wrangler CLI
npm install -g wrangler

# Deploy to Cloudflare Pages
wrangler pages deploy dist
```

**Benefits**:
- ✅ **Free hosting** (Cloudflare Pages free tier)
- ✅ **Global CDN** (served from edge locations worldwide)
- ✅ **Automatic SSL** (HTTPS included)
- ✅ **Fast static serving** (optimized for SPA)
- ✅ **No database needed** (stateless frontend)

**Result**: Frontend available at `https://your-domain.pages.dev` or custom domain

---

#### **Backend (FastAPI) → VPS (Vultr)**

The FastAPI backend is deployed to a **Vultr VPS** ($6/month Compute plan):

**Server Specs**:
- 1 vCPU (AMD)
- 2 GB RAM
- 55 GB SSD
- 2 TB bandwidth

**What runs on Vultr**:
- FastAPI backend application
- PostgreSQL database
- Nginx reverse proxy
- SSL/TLS (Let's Encrypt)
- Optional WireGuard VPN

**Deployment Steps**:

1. Create Vultr account and deploy Ubuntu 24.04 LTS instance
2. Follow the **[VULTR_DEPLOYMENT_GUIDE.md](./VULTR_DEPLOYMENT_GUIDE.md)** for complete setup:
   - Adjust paths from `backend/` to `src/backend/` in the guide
   - System configuration
   - PostgreSQL installation
   - FastAPI application setup
   - Nginx configuration
   - SSL/HTTPS with Let's Encrypt

3. Run production server:
```bash
# Via Systemd service (recommended)
sudo systemctl start familyhub-api.service

# Or manually with gunicorn
cd src/backend
gunicorn -w 4 -k uvicorn.workers.UvicornWorker app.main:app
```

**Result**: Backend API available at `https://api.your-domain.com`

---

#### **Architecture Diagram**

```
┌────────────────────────────────────────────────────────────┐
│                     Cloudflare Pages                        │
│              Vue SPA (Static Assets)                        │
│         https://familyhub.yourdomain.com                   │
└──────────────────────┬─────────────────────────────────────┘
                       │ HTTPS
                       ↓ API Requests
┌────────────────────────────────────────────────────────────┐
│                   Vultr VPS ($6/mo)                         │
│         ┌─────────────────────────────────────┐             │
│         │  Nginx (Reverse Proxy + SSL)        │             │
│         ├─────────────────────────────────────┤             │
│         │  FastAPI Backend (Uvicorn/Gunicorn)│             │
│         ├─────────────────────────────────────┤             │
│         │  PostgreSQL Database                │             │
│         └─────────────────────────────────────┘             │
│         https://api.yourdomain.com:8000/api/*              │
└────────────────────────────────────────────────────────────┘
```

---

#### **Deployment via Docker (Vultr)**

Alternatively, deploy using Docker:

```bash
# Build Docker image
docker build -t familyhub-backend ./src/backend

# Run container
docker run -d \
  --name familyhub-api \
  -p 8000:8000 \
  --env-file .env \
  familyhub-backend

# Start/stop
docker stop familyhub-api
docker start familyhub-api
```

---

#### **Cost Summary**

| Component | Monthly Cost | Annual Cost |
|-----------|--------------|-------------|
| Vultr VPS (Backend + DB) | $6 | $72 |
| Cloudflare Pages (Frontend) | $0 | $0 |
| Domain (optional) | ~$1 | ~$12 |
| SSL Certificate | $0 (Let's Encrypt) | $0 |
| **Total** | **~$7/month** | **~$84/year** |

---

### Run Production Server Locally

For testing before deploying to Vultr:

```bash
cd src/backend
gunicorn -w 4 -k uvicorn.workers.UvicornWorker app.main:app --bind 0.0.0.0:8000
```

## 🧪 Testing

### Test Structure

```
tests/
├── backend/                 # Backend (Python) tests
│   ├── conftest.py         # pytest fixtures and configuration
│   ├── test_health.py      # Health check endpoint tests
│   ├── test_auth.py        # Authentication endpoint tests
│   ├── test_account.py     # Account management tests
│   ├── test_planner.py     # Planner endpoint tests
│   ├── test_appliances.py  # Appliances endpoint tests
│   ├── test_models.py      # Database model tests
│   └── test_database.py    # Database utility tests
│
└── spa/                     # Frontend (Vue) tests
    ├── auth.test.js
    ├── accounts.test.js
    ├── planner-state.test.js
    ├── sleep.test.js
    ├── todo-list.test.js
    ├── feature-flags.test.js
    ├── github-discussion.test.js
    ├── d1-planner.test.js
    ├── fixtures/
    └── api/
```

### Backend Tests

Run all backend tests:

```bash
cd src/backend
pytest                  # Run all tests
pytest -v              # Verbose output
pytest --cov           # With coverage report
pytest tests/backend/test_health.py  # Specific test file
pytest tests/backend/test_health.py::test_health_check  # Specific test
```

**Test Coverage**:
- ✅ Health check endpoint
- ✅ Authentication endpoints (register, login, logout)
- ✅ Account management endpoints
- ✅ Planner endpoints
- ✅ Appliances endpoints
- ✅ Database models (User, Family, FamilyMembership, FamilySession)
- ✅ Database initialization and sessions

**Test Database**: All backend tests use an in-memory SQLite database for fast, isolated testing.

### Frontend Tests

Run all frontend tests:

```bash
cd src/spa
npm run test
```

---

### Common Testing Commands

**From root directory**:

```bash
# Run all tests (backend + frontend)
npm run test:all  # (requires setup script)

# Run only backend tests
cd src/backend && pytest

# Run only frontend tests
cd src/spa && npm run test

# Run with coverage
cd src/backend && pytest --cov=app
```

### Writing New Tests

**Backend Test Example**:

```python
def test_new_feature(client, db):
    """Test description."""
    response = client.get("/api/endpoint")
    assert response.status_code == 200
    assert "expected_key" in response.json()
```

**Frontend Test Example** (Jest):

```javascript
describe('New Feature', () => {
  test('should work correctly', () => {
    expect(true).toBe(true);
  });
});
```

## 📋 Database Models

The FastAPI backend includes these SQLAlchemy ORM models:

| Model | Purpose |
|-------|---------|
| `User` | User accounts with email and authentication |
| `Family` | Family groups with shared planners |
| `FamilyMembership` | User-to-family relationships with roles (owner/member) |
| `FamilySession` | Session token storage for authentication |
| `EmailToken` | Email verification tokens for account creation |
| `FamilyPlanner` | Shared planner state per family (activities, completion counts) |
| `Appliance` | Appliance catalog (Activity Planner, Sound Space, etc.) |
| `FamilyAppliance` | Per-family appliance settings (enabled/disabled) |

## 🔒 Security Features

- ✅ **Password Hashing**: bcrypt with secure rounds
- ✅ **JWT Tokens**: Stateless token authentication (optional)
- ✅ **Session Management**: HTTP-only secure cookies
- ✅ **Email Verification**: Token-based email confirmation
- ✅ **CORS Configuration**: Restricts cross-origin requests
- ✅ **Dependency Injection**: Type-safe database session management
- ✅ **Environment Secrets**: All sensitive data externalized via .env

## 🛣️ Development Workflow

### Local Development

**Terminal 1 - Backend**:
```bash
cd src/backend
source venv/bin/activate
uvicorn app.main:app --reload
```

**Terminal 2 - Frontend**:
```bash
cd src/spa
npm run dev
```

### Making API Changes

1. Update the Pydantic schema in `src/backend/app/schemas/__init__.py`
2. Update the SQLAlchemy model in `src/backend/app/models/__init__.py` (if needed)
3. Implement the endpoint in `src/backend/app/api/*.py`
4. Test with Swagger UI at http://localhost:8000/docs
5. Update the Vue service in `src/spa/services/*.js`

### Database Changes

For schema changes (after phase 1):

```bash
# Create a new Alembic migration
alembic revision --autogenerate -m "describe your change"

# Apply the migration
alembic upgrade head
```

## 🚀 Production Deployment

### Overview

For production, we use a **frontend-backend separation** approach:
- **Frontend**: Served from Cloudflare Pages (free global CDN)
- **Backend**: Vultr VPS ($6/month) with PostgreSQL and Nginx
- **Total Cost**: ~$7/month

### Technology Stack

| Component | Service | Cost | Details |
|-----------|---------|------|---------|
| **Frontend (SPA)** | Cloudflare Pages | Free | Vue.js built app, automatic deployments from git |
| **Backend API** | Vultr VPS (CX21) | $6/month | FastAPI + Nginx + PostgreSQL |
| **Domain** | Namecheap/Cloudflare | ~$1/month | Custom domain with DNS |
| **SSL/TLS** | Cloudflare (Free) + Let's Encrypt | Free | Auto-renewing certificates |
| **VPN** | Tailscale (Optional) | Free/Paid | Secure VPS access, optional add-on |

### Vultr VPS Recommendation

**Recommended Plan**: CX21 or CX22
- **CPU**: 2 cores
- **RAM**: 4GB (CX21) or 8GB (CX22)
- **SSD**: 60GB (CX21) or 120GB (CX22)
- **Cost**: $6/month (CX21) or $12/month (CX22)

**Why CX21/CX22**:
- Enough resources for FastAPI + PostgreSQL + Nginx
- Room for future growth (mobile apps, webhooks, background jobs)
- Simple vertical scaling to CX31 if needed
- Good price-to-performance ratio

**Location**: Frankfurt or Singapore (closest to your users)

### Deployment Architecture

```
                              Internet
                                 |
        ┌────────────────────────┼────────────────────────┐
        |                        |                        |
    Cloudflare Pages       Cloudflare Nameserver      Let's Encrypt
   (Frontend SPA)          (DNS Resolution)           (SSL Certificates)
        |                        |                        |
        └────────────────────────┼────────────────────────┘
                                 |
                          Vultr VPS (CX21)
                                 |
        ┌────────────────────────┼────────────────────────┐
        |                        |                        |
      Nginx              FastAPI Backend            PostgreSQL DB
   (Reverse Proxy)      (Python + SQLAlchemy)       (Production DB)
   - Certs (LE)         - API endpoints              - User data
   - Static redirect    - Auth (JWT/Cookie)         - Families
   - Rate limit         - Business logic             - Planner data
                        - CORS config
```

### Frontend Deployment (Cloudflare Pages)

**Prerequisites**:
- GitHub repository connected to Cloudflare
- Repository contains `src/spa/` folder

**Steps**:

1. **Connect Repository**
   - Go to [Cloudflare Pages](https://pages.cloudflare.com)
   - Click "Create a project"
   - Select your GitHub repository
   - Authorize Cloudflare to access your repo

2. **Configure Build Settings**
   - **Framework**: Vue.js
   - **Build command**: `npm run build`
   - **Build output directory**: `src/spa/dist`
   - **Environment variables**: set `BACKEND_URL` (e.g. `https://api.yourdomain.com`) in Pages → Settings → Variables.
     `functions/_middleware.js` then proxies every `/api/*` request (cookies included) to FastAPI:
     `Browser → Cloudflare Pages Function proxy → FastAPI`. Don't set `VITE_API_URL`; the SPA stays same-origin.
     Run the backend with `DEBUG=False` so the session cookie is `Secure`.

3. **Custom Domain**
   - Add custom domain in Pages settings
   - Update DNS nameservers to Cloudflare
   - SSL/TLS automatically provisioned

4. **Automatic Deployments**
   - Every push to main/specified branch auto-deploys
   - Preview deployments for pull requests
   - Easy rollback to previous deployments

**Alternative**: Manual deployment using `wrangler` CLI
```bash
npm install -g wrangler
wrangler pages deploy src/spa/dist
```

### Backend Deployment (Vultr VPS)

**Prerequisites**:
- Vultr account with VPS provisioned
- SSH access to VPS
- Domain pointing to VPS IP via Cloudflare DNS

**Step 1: Initial VPS Setup**

```bash
# SSH into VPS
ssh root@<VPS_IP>

# Update system packages
apt update && apt upgrade -y

# Install required packages
apt install -y python3.11 python3.11-venv python3-pip \
              postgresql postgresql-contrib \
              nginx curl wget git supervisor

# Create app user
useradd -m -s /bin/bash familyhub
su - familyhub
```

**Step 2: Clone Repository**

```bash
# As familyhub user
cd /home/familyhub
git clone https://github.com/JustinQHu/FamilyHub.git
cd FamilyHub/src/backend
```

**Step 3: Setup Python Environment**

```bash
# Create virtual environment
python3.11 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

**Step 4: Configure PostgreSQL**

```bash
# As root, switch to postgres user
sudo -u postgres psql

# Create database and user
CREATE DATABASE familyhub;
CREATE USER familyhub_user WITH PASSWORD 'strong_password_here';
ALTER ROLE familyhub_user SET client_encoding TO 'utf8';
ALTER ROLE familyhub_user SET default_transaction_isolation TO 'read committed';
ALTER ROLE familyhub_user SET default_transaction_deferrable TO on;
ALTER ROLE familyhub_user SET timezone TO 'UTC';
GRANT ALL PRIVILEGES ON DATABASE familyhub TO familyhub_user;
\q
```

**Step 5: Configure Application**

```bash
# As familyhub user, create .env
cd /home/familyhub/FamilyHub/src/backend
cp .env.example .env

# Edit .env with production values:
# DATABASE_URL=postgresql://familyhub_user:password@localhost:5432/familyhub
# ENVIRONMENT=production
# SECRET_KEY=<generate-secure-key>
# CORS_ORIGINS=["https://yourdomain.com"]

# Initialize database
source venv/bin/activate
python -c "from app.database import init_db; from app import models; init_db()"
```

**Step 6: Create Systemd Service**

```bash
# As root, create service file
sudo nano /etc/systemd/system/familyhub.service

# Paste the following:
[Unit]
Description=FamilyHub FastAPI Application
After=network.target postgresql.service

[Service]
Type=notify
User=familyhub
WorkingDirectory=/home/familyhub/FamilyHub/src/backend
Environment="PATH=/home/familyhub/FamilyHub/src/backend/venv/bin"
ExecStart=/home/familyhub/FamilyHub/src/backend/venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target

# Enable and start service
sudo systemctl daemon-reload
sudo systemctl enable familyhub
sudo systemctl start familyhub
sudo systemctl status familyhub
```

**Step 7: Configure Nginx Reverse Proxy**

```bash
# As root, create Nginx config
sudo nano /etc/nginx/sites-available/familyhub

# Paste the following:
server {
    listen 80;
    server_name api.yourdomain.com;

    # Redirect to HTTPS
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name api.yourdomain.com;

    # SSL certificates (use Certbot with Let's Encrypt)
    ssl_certificate /etc/letsencrypt/live/api.yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/api.yourdomain.com/privkey.pem;

    # Security headers
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-Frame-Options "DENY" always;

    # Reverse proxy to FastAPI
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}

# Enable the site
sudo ln -s /etc/nginx/sites-available/familyhub /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

**Step 8: Setup SSL with Let's Encrypt**

```bash
# Install Certbot
sudo apt install -y certbot python3-certbot-nginx

# Get SSL certificate
sudo certbot certonly --standalone -d api.yourdomain.com

# Auto-renew (cron job, usually installed automatically)
sudo systemctl enable certbot.timer
```

**Step 9: Configure Cloudflare DNS**

1. Go to Cloudflare Dashboard
2. Add DNS record:
   - **Type**: A
   - **Name**: api
   - **IPv4 address**: <VPS_IP>
   - **Proxy status**: DNS only (or Proxied for Cloudflare protection)

### Monitoring & Maintenance

**Check Application Status**:
```bash
# View service logs
sudo journalctl -u familyhub -f

# Check Nginx status
sudo systemctl status nginx

# Monitor resources
top
df -h
```

**Update Application**:
```bash
cd /home/familyhub/FamilyHub
git pull origin main
cd src/backend

# Activate venv and install updates
source venv/bin/activate
pip install -r requirements.txt

# Restart service
sudo systemctl restart familyhub
```

**Database Backups**:
```bash
# Backup PostgreSQL
pg_dump -U familyhub_user familyhub > familyhub_$(date +%Y%m%d).sql

# Store backup securely (e.g., upload to S3)
```

### Optional: VPN Access to VPS

For secure admin access, set up Tailscale:

```bash
# On VPS
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up

# On your local machine
# Install Tailscale and authenticate
# Access VPS at its Tailscale IP
```

---

## 📊 Backend Implementation Status

### ✅ Completed

**Phase 1 - Project Setup**
- [x] FastAPI project structure with async support
- [x] SQLAlchemy ORM with 11 database models
- [x] Pydantic schemas for type-safe APIs
- [x] Authentication (JWT tokens, session cookies, bcrypt hashing)
- [x] CORS middleware configuration
- [x] Static SPA file serving
- [x] Docker & deployment-ready config

**Phase 2 - Core API (13 endpoints, 31 tests)**
- [x] Email authentication & link-based sign-in
- [x] Account management (profile, family switching)
- [x] Family management (create, invite, join)
- [x] Planner sync with revision control (GET/PUT)
- [x] Appliances management (get, enable/disable)
- [x] Comprehensive pytest suite with database isolation

**Phase 3 Sprint 1 - Advanced Planner Items CRUD (7 endpoints, 25 tests)** ✅
- [x] PlannerItem & PlannerItemCompletion models
- [x] Full CRUD for planner items (create, read, update, delete)
- [x] Item completion tracking with history
- [x] Status management (pending/completed with reset)
- [x] Filtering by status
- [x] Family isolation on all endpoints
- [x] 25 comprehensive integration tests (100% passing)

### 🔮 Planned

**Phase 3 Sprint 2-6** (remaining sprints):
- [ ] Statistics & Activity History (most popular items, activity feed, member stats)
- [ ] Advanced Appliances (categories, favorites, ratings)
- [ ] RBAC Enhancement (Owner/Manager/Member/Viewer roles)
- [ ] Audit Logging (track significant actions)
- [ ] Family & User Settings (preferences, notifications)

## 📈 API Summary

**Total Endpoints**: 20 implemented and tested  
**Total Tests**: 75 passing ✅  
**Code Added**: ~2,200 lines (models, endpoints, tests)

| Component | Phase | Endpoints | Tests | Status |
|-----------|-------|-----------|-------|--------|
| Authentication | 2 | 3 | 10 | ✅ Complete |
| Account Management | 2 | 4 | 9 | ✅ Complete |
| Planner (Basic) | 2 | 2 | 8 | ✅ Complete |
| Appliances | 2 | 4 | 4 | ✅ Complete |
| **Planner Items (Advanced)** | **3.1** | **7** | **25** | **✅ Complete** |
| Statistics | 3.2 | — | — | 🔮 Planned |

## 🚦 Getting Help

### Documentation

- **API Docs**: http://localhost:8000/docs (interactive Swagger UI)
- **Code Structure**: See [Project Structure](#-project-structure) section
- **Database**: See [Database Models](#-database-models) section
- **Configuration**: See [Configuration](#-configuration) section

### Common Issues

**Backend won't start**:
```bash
# Make sure venv is activated
source backend/venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Check Python version
python --version  # Should be 3.11+
```

**Port already in use**:
```bash
# Backend on custom port
uvicorn app.main:app --reload --port 8001

# Frontend on custom port
npm run dev -- --port 5174
```

**Database issues**:
```bash
# Reset local database
rm backend/familyhub.db
python -c "from app.database import init_db; init_db()"
```

## 🤝 Contributing

- **Backend**: Follow PEP 8, use type hints, write tests
- **Frontend**: Follow Vue 3 Composition API conventions, use TypeScript
- Ensure all tests pass before submitting PRs
- Keep documentation updated with code changes

## 📄 License

[Add license information]

## 👥 Support

For issues, questions, or feature requests, please use the GitHub issue tracker.

---

**Current Status**: 🟢 Phase 3 Sprint 1 Complete - 20 endpoints, 75 tests passing  
**Backend**: Production-ready with authentication, family isolation, and comprehensive testing  
**Next**: Phase 3 Sprint 2 (Statistics & Activity History)  
**Last Updated**: December 2024
