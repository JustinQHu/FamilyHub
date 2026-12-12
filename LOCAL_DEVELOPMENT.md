# Local Development Guide

This guide walks you through setting up FamilyHub for local development with SQLite.

## 🚀 Quick Start (< 5 minutes)

### 1. Run Backend Setup Script

```bash
cd src/backend
bash setup-local.sh
```

This will:
- ✅ Create `.env` file from `.env.example`
- ✅ Create Python virtual environment
- ✅ Install dependencies
- ✅ Initialize SQLite database (`familyhub.db`)

### 2. Start Backend Server (Terminal 1)

```bash
cd src/backend
source venv/bin/activate
uvicorn app.main:app --reload
```

✅ Backend running at: http://localhost:8000
✅ API Docs: http://localhost:8000/docs
✅ Health check: http://localhost:8000/api/health

### 3. Start Frontend (Terminal 2)

```bash
cd src/spa
npm install  # only needed first time
npm run dev
```

✅ Frontend running at: http://localhost:5173 or http://localhost:5174
✅ Vue app ready to use
✅ Hot module reload enabled

### 4. Open in Browser

Visit http://localhost:5173 (or 5174 if port in use)

You should see the **FamilyHub homepage** with:
- "Make room for what matters" headline
- Welcome section with features
- Email sign-in form

---

## 📊 Local Database

**Type**: SQLite (file-based)  
**Location**: `src/backend/familyhub.db`  
**Setup**: Automatic (created by setup script)  
**Tables**: 8 tables for multi-tenant architecture

### Database Tables

```
├── users                  # User accounts (email-based)
├── families               # Family groups
├── family_memberships     # User-family relationships with roles
├── family_sessions        # Active sessions for logged-in users
├── family_planners        # Planner state per family
├── appliances             # Available appliances/features
├── family_appliances      # Family-specific appliance settings
└── email_tokens           # Email verification tokens
```

### Database Operations

#### Reset Database

To start fresh with an empty database:

```bash
cd src/backend

# Option 1: Delete the database file (recreates on next server start)
rm familyhub.db

# Option 2: Reinitialize without deleting
python -c "from app.database import init_db; from app import models; init_db()"

# Option 3: Use sqlite3 to inspect
sqlite3 familyhub.db ".tables"
```

#### Query Database

```bash
cd src/backend
source venv/bin/activate
python -c "
from app.database import SessionLocal
from app.models import User, Family

db = SessionLocal()
print(f'Users: {db.query(User).count()}')
print(f'Families: {db.query(Family).count()}')
db.close()
"
```

---

## 🔧 Frontend-Backend Communication

### Local Development Setup

The frontend and backend communicate across different ports:

- **Frontend** (Vite dev server): http://localhost:5173 or 5174
- **Backend** (FastAPI): http://localhost:8000

This is configured in:

1. **Frontend**: `src/spa/.env.local`
   ```env
   VITE_API_URL=http://localhost:8000
   ```

2. **Backend**: `src/backend/app/config.py`
   ```python
   CORS_ORIGINS = [
       "http://localhost:5173",
       "http://localhost:5174",  # For port conflicts
       "http://localhost:8000",
       # ... other allowed origins
   ]
   ```

### API Services

Frontend services automatically use the configured API URL:

- `src/spa/services/account.js` - Account management
- `src/spa/services/plannerSync.js` - Planner data sync

No hardcoding of URLs needed!

---

## 🧪 Testing

### Run Backend Tests

```bash
cd /path/to/project  # project root
source src/backend/venv/bin/activate
pytest -v              # Run all tests
pytest tests/backend/test_models.py -v  # Specific test file
pytest -k test_user    # Tests matching pattern
```

**Test Status**: 13/25 passing
- ✅ Database initialization working
- ✅ Model creation tests passing
- 🔄 Auth endpoints pending implementation

### Test Files Location

```
tests/
├── backend/
│   ├── conftest.py          # Shared fixtures
│   ├── test_auth.py
│   ├── test_account.py
│   ├── test_planner.py
│   ├── test_appliances.py
│   ├── test_models.py
│   ├── test_database.py
│   └── test_health.py
└── spa/
    └── fixtures/
```

---

## 🐛 Troubleshooting

### Frontend Won't Load

**Error**: "Cannot GET /src/main.js"
- **Fix**: Vite automatically loads relative paths. The index.html script src should be `./main.js`, not `/src/main.js`. ✅ Already fixed in current setup.

### "Port already in use" Errors

**Port 5173 in use** → Vite automatically tries 5174, 5175, etc.
```bash
# Frontend will tell you which port it's using:
# ➜  Local:   http://localhost:5174/
```

**Port 8000 in use** → Specify different port:
```bash
cd src/backend && source venv/bin/activate
uvicorn app.main:app --reload --port 8001
```

Then update frontend `.env.local`:
```env
VITE_API_URL=http://localhost:8001
```

### Frontend Can't Connect to Backend

**Error**: "Network error" or "Failed to fetch"
- Check backend is running: `curl http://localhost:8000/api/health`
- Verify CORS origins include frontend URL in `src/backend/app/config.py`
- Check frontend `.env.local` has correct `VITE_API_URL`

### "bad interpreter: No such file or directory"

Virtual environment has broken shebang paths (from directory relocation):
```bash
# The setup-local.sh script automatically detects and fixes this
# Simply run setup-local.sh again:
bash setup-local.sh

# Or manually:
rm -rf venv
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### "Database is locked"

SQLite error when multiple processes access `familyhub.db`:
- Close other terminal windows using the database
- Delete `familyhub.db` and reinitialize

### "No module named 'app'"

Python path issue:
```bash
# Make sure you're in the backend directory and venv is activated
cd src/backend
source venv/bin/activate
python -c "import app; print('OK')"
```

---

## 📚 Useful Commands

```bash
# Backend
cd src/backend
source venv/bin/activate          # Activate venv
deactivate                         # Deactivate venv
pip install -r requirements.txt    # Install dependencies
pip list                           # List installed packages
pytest                             # Run all tests
pytest -v --tb=short              # Verbose with short tracebacks
python -c "from app.database import init_db; init_db()"  # Init DB

# Frontend
cd src/spa
npm install                        # Install dependencies
npm run dev                        # Start dev server
npm run build                      # Build for production
npm run preview                    # Preview production build

# Database
sqlite3 familyhub.db ".tables"    # List tables
sqlite3 familyhub.db ".schema users"  # View schema
```

---

## 🚀 When Ready for Production

See [Production Deployment](#-production-build--deployment) in the main README for deploying to Vultr with PostgreSQL.

---

## 💡 Tips

- Both frontend and backend watch for file changes and hot-reload
- Keep two terminal windows open: one for backend, one for frontend
- Vue DevTools available at http://localhost:5173/__devtools__/
- FastAPI interactive API docs at http://localhost:8000/docs
- Database resets on `familyhub.db` file deletion (recreated on server start)

---

## 🔍 Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Browser                              │
│              http://localhost:5173                      │
└──────────────────────┬──────────────────────────────────┘
                       │
                       │ CORS requests
                       │
        ┌──────────────▼──────────────┐
        │   Vite Dev Server           │
        │   (src/spa/.env.local)      │
        │   VITE_API_URL=...          │
        └──────────────┬──────────────┘
                       │
                       │ http://localhost:8000/api/*
                       │
        ┌──────────────▼──────────────┐
        │   FastAPI Backend           │
        │   (src/backend/)            │
        │   SQLite: familyhub.db      │
        └─────────────────────────────┘
```

---

Generated: 2024
Part of FamilyHub project documentation


### Inspect Database

```bash
cd src/backend

# Interactive SQLite shell
sqlite3 familyhub.db

# In SQLite shell:
# .tables                    # List all tables
# SELECT * FROM users;      # Query users table
# .schema users              # View users table schema
# .exit                      # Exit
```

Or use a GUI tool like [SQLite Browser](https://sqlitebrowser.org/)

---

## 🧪 Running Tests

```bash
cd src/backend

# Run all tests
pytest

# Run specific test file
pytest tests/backend/test_health.py

# Run with coverage
pytest --cov=app

# Run with verbose output
pytest -v
```

**Test Database**: Tests use an in-memory SQLite database (doesn't affect your local `familyhub.db`)

---

## 🔧 Development Workflow

### Terminal 1: Backend

```bash
cd src/backend
source venv/bin/activate
uvicorn app.main:app --reload
```

### Terminal 2: Frontend

```bash
cd src/spa
npm run dev
```

### Terminal 3: Testing (Optional)

```bash
cd src/backend
pytest --watch  # requires pytest-watch plugin
```

---

## 📝 Environment Configuration

Edit `src/backend/.env` to customize:

```ini
# Debug mode
DEBUG=True

# Database (already set to SQLite)
DATABASE_URL=sqlite:///./familyhub.db

# Security - UPDATE THIS!
SECRET_KEY=change-me-to-a-random-32-character-string

# Frontend URL (for CORS)
FRONTEND_URL=http://localhost:5173

# Email settings (for development)
EMAIL_PROVIDER=console  # Logs emails to console instead of sending
```

---

## 🐛 Troubleshooting

### "Command not found: python3"
Install Python 3.11+ from https://www.python.org/

### "ModuleNotFoundError: No module named 'app'"
Make sure you:
1. `cd src/backend`
2. `source venv/bin/activate`
3. Run from the backend directory

### "bad interpreter: No such file or directory"
Virtual environment has broken shebang paths (from directory relocation):
```bash
# The setup-local.sh script automatically detects and fixes this
# Simply run setup-local.sh again:
bash setup-local.sh

# Or manually:
rm -rf venv
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### "Database is locked"
SQLite error when multiple processes access `familyhub.db`:
- Close other terminal windows using the database
- Delete `familyhub.db` and reinitialize

### "Port 8000 already in use"
```bash
# Run on different port
uvicorn app.main:app --reload --port 8001
```

### "Port 5173 already in use"
```bash
# Run on different port
npm run dev -- --port 5174
```

---

## 📚 Useful Commands

```bash
# Backend
cd src/backend
source venv/bin/activate          # Activate venv
deactivate                         # Deactivate venv
pip install -r requirements.txt    # Install dependencies
pip list                           # List installed packages
pytest                             # Run tests
python -c "from app.database import init_db; init_db()"  # Init DB

# Frontend
cd src/spa
npm install                        # Install dependencies
npm run dev                        # Start dev server
npm run build                      # Build for production
npm run preview                    # Preview production build
```

---

## 🚀 When Ready for Production

See [Production Deployment](#-production-build--deployment) in the main README for deploying to Vultr with PostgreSQL.

---

## 💡 Tips

- **Hot reload**: Both backend (via `--reload`) and frontend (via Vite) have hot reload enabled
- **API Docs**: Visit http://localhost:8000/docs to explore API endpoints
- **Database backup**: SQLite `familyhub.db` is easy to backup (just copy the file)
- **Environment**: Keep `.env` with sensitive data out of git (already in `.gitignore`)

---

## 📞 Need Help?

- Check backend logs in Terminal 1
- Check frontend logs in Terminal 2
- Review API documentation at http://localhost:8000/docs
- Check test files in `tests/backend/` for usage examples
