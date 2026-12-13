#!/bin/bash

# FamilyHub Local Development Setup Script
# Sets up backend with SQLite database for local development

set -e
cd "$(dirname "${BASH_SOURCE[0]}")"

echo "🚀 FamilyHub Backend - Local Development Setup"
echo "=============================================="

# Check if .env exists
if [ ! -f .env ]; then
    echo "📋 Creating .env file from .env.example..."
    cp .env.example .env
    echo "✅ .env created. Please review and update if needed:"
    echo "   - Update SECRET_KEY with a random 32+ character string"
    echo "   - Set BACKEND_API_KEY to a separate random key (openssl rand -hex 32)"
    echo "   - Configure email settings if testing email features"
else
    echo "✅ .env file already exists"
fi

# Check Python version
echo ""
echo "🐍 Checking Python version..."
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
echo "   Python version: $PYTHON_VERSION"

# Check if venv needs to be recreated (shebang paths might be broken after moving directories)
RECREATE_VENV=false
if [ -d "venv" ]; then
    # Test if venv works by checking if pip is usable
    if ! venv/bin/pip --version >/dev/null 2>&1; then
        echo "⚠️  Virtual environment is broken (likely from directory move)"
        RECREATE_VENV=true
    fi
fi

# Create or recreate virtual environment
if [ ! -d "venv" ] || [ "$RECREATE_VENV" = true ]; then
    if [ "$RECREATE_VENV" = true ]; then
        echo ""
        echo "🗑️  Removing broken virtual environment..."
        rm -rf venv
    fi
    
    echo ""
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
    echo "✅ Virtual environment created"
else
    echo ""
    echo "✅ Virtual environment already exists and working"
fi

# Activate virtual environment
echo ""
echo "🔄 Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo ""
echo "📥 Installing dependencies..."
pip install -q -r requirements.txt
echo "✅ Dependencies installed"

# Initialize database
echo ""
echo "🗄️  Migrating and checking the local SQLite database..."
python -c "
from pathlib import Path
from alembic import command
from alembic.config import Config
from app.database import engine, init_db
from app import models

if engine.url.get_backend_name() != 'sqlite' or not engine.url.database or engine.url.database == ':memory:' or engine.url.query.get('mode') == 'memory':
    raise SystemExit('Local setup requires a file-based SQLite DATABASE_URL. Check src/backend/.env and your environment.')

init_db()
command.check(Config('alembic.ini'))
print('✅ Database schema is up to date at:', Path(engine.url.database).resolve())
"

# Show summary
echo ""
echo "=============================================="
echo "✨ Setup Complete!"
echo "=============================================="
echo ""
echo "📝 Next steps:"
echo "   1. Source the virtual environment:"
echo "      source venv/bin/activate"
echo ""
echo "   2. Start the development server:"
echo "      uvicorn app.main:app --reload"
echo ""
echo "   3. Set the same BACKEND_API_KEY in the Vite server environment, start"
echo "      the frontend, then visit http://localhost:5173/docs"
echo ""
echo "📊 Database:"
echo "   Type: SQLite (local file-based; path shown above)"
echo ""
echo "🧪 Run tests:"
echo "   pytest -v"
echo ""
