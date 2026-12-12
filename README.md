# FamilyHub

FamilyHub is a modern web application with two core features: **Activity Planner**, a shared activity picker, and **Sound Space**, a device-local background-noise player for focus, relaxation, and sleep.

**Architecture**: FastAPI backend + Vue.js SPA, moving away from Cloudflare Workers to a more scalable, traditional backend approach.

**Production Deployment**:
- 🌍 **Frontend**: Cloudflare Pages (free global CDN)
- 🖥️ **Backend**: Vultr VPS ($6/month) with PostgreSQL and Nginx
- 📊 **Total Cost**: ~$7/month (includes SSL, all services)

It supports two **deployment modes** that control authentication and data persistence:

- **Simple mode** (`DEPLOYMENT_MODE=simple`): Shared passcode protection and planner data persisted locally.
- **Full mode** (`DEPLOYMENT_MODE=full`): Multi-tenant email authentication, family management, invitations, and planner data persisted in the backend database. Families and their data are isolated.

**Everything is controlled by `DEPLOYMENT_MODE`. Both modes always require authentication and always persist data.**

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

### Simple Mode (Default)

Open the app and log in with the shared passcode. Use the navigation menu to switch between Activity Planner and Sound Space; the menu moves to the top on smaller screens.

### Full Mode

Visit the home page to sign in with email or register. After confirming your email link, create a family or join an invited one. Each family has its own planner; you can switch between families you are a member of. Sound Space settings remain local to your browser.

| Page | URL | Purpose |
| --- | --- | --- |
| Home / Login | `/` | Registration, sign-in, and family selection (full mode only). In simple mode, redirects to Activity Planner after passcode login. |
| Activity Planner | `/planner/` | Manage, choose, and track family activities. Protected by passcode (simple mode) or email login (full mode). |
| Sound Space | `/sleep/` | Play background noise for focus, relaxation, or sleep. Protected by passcode (simple mode) or email login (full mode). |

Direct visits and refreshes work at each URL. The Vue app handles all client-side routing.

### Activity Planner

- Add family activities and prevent duplicate pending entries.
- Edit pending activities while preserving their completion history.
- Remove activities that are no longer desired.
- Spin an animated, weighted chooser that favors activities completed fewer times.
- Mark the selected activity completed, view completion counts, and move activities back to the pending list.
- Synchronize the shared planner through the FastAPI backend.

**Simple mode**: Planner is shared across all users with the passcode.  
**Full mode**: Each family has an isolated planner; members see only their family's activities.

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

### Setup Backend

1. Navigate to backend directory:
```bash
cd backend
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

### Setup Frontend

1. Navigate to root directory:
```bash
cd ..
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

## 🐳 Docker Setup (Optional)

For a complete local environment with PostgreSQL:

```bash
cd backend
docker-compose up
```

This starts:
- FastAPI backend at http://localhost:8000
- PostgreSQL database at localhost:5432

## 📦 Project Structure

```
FamilyHub/
├── backend/                     # Python FastAPI backend
│   ├── app/
│   │   ├── models/             # SQLAlchemy ORM models
│   │   │   └── __init__.py     # User, Family, Appliance, etc.
│   │   ├── schemas/            # Pydantic request/response schemas
│   │   │   └── __init__.py
│   │   ├── crud/               # Database CRUD operations
│   │   │   └── __init__.py
│   │   ├── api/                # API endpoints
│   │   │   ├── health.py       # GET /api/health
│   │   │   ├── auth.py         # POST /api/auth/*
│   │   │   ├── account.py      # GET/POST /api/account
│   │   │   ├── planner.py      # GET/PUT /api/planner
│   │   │   └── appliances.py   # GET/POST /api/family/appliances/*
│   │   ├── utils/
│   │   │   └── auth.py         # Token, JWT, hashing utilities
│   │   ├── config.py           # Configuration & environment settings
│   │   ├── database.py         # SQLAlchemy setup & session management
│   │   └── main.py             # FastAPI app initialization & SPA routing
│   ├── tests/                  # pytest tests (ready for implementation)
│   ├── requirements.txt         # Python dependencies
│   ├── .env.example             # Environment configuration template
│   ├── Dockerfile               # Production Docker image
│   ├── docker-compose.yml       # Local development with PostgreSQL
│   └── setup.sh                 # Quick setup script
├── src/                         # Vue.js frontend
│   ├── pages/
│   │   ├── HomePage.vue        # Login/registration (full mode)
│   │   ├── PlannerPage.vue     # Activity Planner
│   │   └── SleepPage.vue       # Sound Space
│   ├── components/             # Reusable components
│   ├── stores/                 # Pinia stores (TODO list, spinner, completed)
│   ├── services/               # API services (account, planner, sleep)
│   ├── App.vue                 # App shell
│   └── main.js                 # Vue app bootstrap
├── package.json
├── vite.config.js
├── tsconfig.json
└── README.md                    # This file
```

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
# SQLite for development: sqlite:///./familyhub.db
# PostgreSQL for production: postgresql://user:password@localhost/familyhub
DATABASE_URL=sqlite:///./familyhub.db

# Security
SECRET_KEY=your-32-character-secret-key-here
DEPLOYMENT_MODE=simple  # or 'full'

# Email configuration (for full mode)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-app-password
EMAILS_FROM_EMAIL=noreply@familyhub.local

# Frontend configuration
FRONTEND_URL=http://localhost:5173
```

### Deployment Modes

**Simple Mode** (`DEPLOYMENT_MODE=simple`):
- Shared passcode authentication
- Single planner shared by all users
- Minimal configuration
- Best for personal/family use

**Full Mode** (`DEPLOYMENT_MODE=full`):
- Email-based multi-tenant authentication
- Family management and invitations
- Isolated data per family
- Production-ready
- Requires SMTP configuration

## 🏭 Production Build & Deployment

### Build Frontend

```bash
npm run build
```

The compiled SPA will be in `dist/`.

### Production Deployment

FamilyHub uses a **split deployment architecture** for optimal performance and cost:

#### **Frontend (Vue SPA) → Cloudflare Pages**

The Vue SPA is deployed to **Cloudflare Pages** (free tier):

```bash
# Build Vue app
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
docker build -t familyhub-backend ./backend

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
cd backend
gunicorn -w 4 -k uvicorn.workers.UvicornWorker app.main:app --bind 0.0.0.0:8000
```

## 🧪 Testing

### Backend Tests

```bash
cd backend
pytest                  # Run all tests
pytest -v              # Verbose
pytest --cov           # With coverage
```

### Frontend Tests

```bash
npm run test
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
cd backend
source venv/bin/activate
uvicorn app.main:app --reload
```

**Terminal 2 - Frontend**:
```bash
npm run dev
```

### Making API Changes

1. Update the Pydantic schema in `backend/app/schemas/__init__.py`
2. Update the SQLAlchemy model in `backend/app/models/__init__.py` (if needed)
3. Implement the endpoint in `backend/app/api/*.py`
4. Test with Swagger UI at http://localhost:8000/docs
5. Update the Vue service in `src/services/*.js`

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
