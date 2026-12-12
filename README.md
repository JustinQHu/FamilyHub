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

### Quick Setup (Recommended)

For the fastest local setup with SQLite:

```bash
# Backend setup
cd src/backend
bash setup-local.sh

# This automatically:
# - Creates .env file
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

**→ See [LOCAL_DEVELOPMENT.md](./LOCAL_DEVELOPMENT.md) for detailed setup and troubleshooting**

---

### Manual Setup

If you prefer to set up manually:

#### Setup Backend

1. Navigate to backend directory:
```bash
cd src/backend
```

2. Create virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Create `.env` from template:
```bash
cp .env.example .env
```

5. Initialize database and start server:
```bash
# Create tables
python -c "from app.database import init_db; init_db()"

# Start development server (auto-reload enabled)
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

✅ Backend running at: http://localhost:8000
✅ API Docs: http://localhost:8000/docs

#### Setup Frontend

1. Navigate to SPA directory:
```bash
cd src/spa
```

2. Install dependencies:
```bash
npm install
```

3. Start development server:
```bash
npm run dev
```

✅ Frontend running at: http://localhost:5173

### Access Application

- **Frontend (dev)**: http://localhost:5173
- **API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs

### Quick Setup from Root

For convenience, you can also run from the root directory:

```bash
# Install both backend and SPA dependencies
npm run install

# Start frontend
npm run dev

# In another terminal, start backend
cd src/backend
source venv/bin/activate
uvicorn app.main:app --reload
```

## 🐳 Docker Setup (Optional)

For a complete local environment with PostgreSQL:

```bash
cd src/backend
docker-compose up
```

This starts:
- FastAPI backend at http://localhost:8000
- PostgreSQL database at localhost:5432

## 📦 Project Structure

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
│       │   ├── PlannerPage.vue     # Activity Planner
│       │   └── SleepPage.vue       # Sound Space
│       ├── components/             # Reusable components
│       │   ├── TodoList.vue
│       │   ├── TodoListItem.vue
│       │   ├── Spinner.vue
│       │   ├── CompletedList.vue
│       │   ├── AccountPanel.vue
│       │   └── icons/
│       ├── stores/                 # Pinia stores (TODO list, spinner, completed)
│       │   ├── TodoList.js
│       │   ├── SpinList.js
│       │   └── CompletedList.js
│       ├── services/               # API services (account, planner, sleep)
│       │   ├── account.js
│       │   ├── plannerSync.js
│       │   └── sleepAudio.js
│       ├── assets/                 # Static styles and images
│       │   ├── main.css
│       │   └── base.css
│       ├── App.vue                 # App shell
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

- `POST /api/auth/request-link` - Request email verification link
- `POST /api/auth/confirm-link` - Verify email and create session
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
- ✅ Authentication endpoints (request-link, confirm-link, logout)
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

## 📊 Backend Implementation Status

### ✅ Completed (Phase 1)

- [x] FastAPI project structure
- [x] SQLAlchemy ORM models (8 models)
- [x] Pydantic request/response schemas
- [x] Authentication utilities (tokens, hashing, JWT)
- [x] CRUD operations
- [x] API route stubs (5 endpoint modules)
- [x] CORS middleware
- [x] SPA static file serving
- [x] Docker configuration
- [x] .env configuration
- [x] Documentation

### 📋 In Progress (Phase 2)

- [ ] Complete authentication endpoints
- [ ] Email verification flow
- [ ] Session cookie management
- [ ] Account management endpoints
- [ ] Family invitation system
- [ ] Planner sync implementation
- [ ] Appliances management
- [ ] Email integration (SMTP)

### 🔮 Planned (Phase 3+)

- [ ] Frontend service layer migration
- [ ] Vue SPA integration with FastAPI
- [ ] pytest test suite
- [ ] API endpoint documentation
- [ ] Production deployment guides
- [ ] Monitoring and logging
- [ ] CI/CD pipeline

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

**Current Status**: 🟢 Phase 1 Complete - Ready for Phase 2 Implementation
**Last Updated**: December 2024
