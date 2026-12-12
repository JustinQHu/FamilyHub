# Local Development Guide

This guide walks you through setting up FamilyHub for local development with SQLite.

## 🚀 Quick Start (< 5 minutes)

### 1. Run Setup Script

```bash
cd src/backend
bash setup-local.sh
```

This will:
- ✅ Create `.env` file from `.env.example`
- ✅ Create Python virtual environment
- ✅ Install dependencies
- ✅ Initialize SQLite database (`familyhub.db`)

### 2. Start Backend Server

```bash
source venv/bin/activate
uvicorn app.main:app --reload
```

✅ Backend running at: http://localhost:8000
✅ API Docs: http://localhost:8000/docs

### 3. Start Frontend (In Another Terminal)

```bash
cd src/spa
npm install  # only needed first time
npm run dev
```

✅ Frontend running at: http://localhost:5173

---

## 📊 Local Database

**Type**: SQLite (file-based)  
**Location**: `src/backend/familyhub.db`  
**Setup**: Automatic (created by setup script)

### Reset Database

To start fresh with an empty database:

```bash
cd src/backend

# Option 1: Delete the database file
rm familyhub.db

# Option 2: Reinitialize
python -c "from app.database import init_db; init_db()"
```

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
