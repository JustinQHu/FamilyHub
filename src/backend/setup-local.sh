#!/bin/bash

# FamilyHub Local Development Setup Script
# Sets up backend with SQLite database for local development

set -e

echo "🚀 FamilyHub Backend - Local Development Setup"
echo "=============================================="

# Check if .env exists
if [ ! -f .env ]; then
    echo "📋 Creating .env file from .env.example..."
    cp .env.example .env
    echo "✅ .env created. Please review and update if needed:"
    echo "   - Update SECRET_KEY with a random 32+ character string"
    echo "   - Configure email settings if testing email features"
else
    echo "✅ .env file already exists"
fi

# Check Python version
echo ""
echo "🐍 Checking Python version..."
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
echo "   Python version: $PYTHON_VERSION"

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo ""
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
    echo "✅ Virtual environment created"
else
    echo ""
    echo "✅ Virtual environment already exists"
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
echo "🗄️  Initializing SQLite database..."
python -c "from app.database import init_db; init_db()" 2>/dev/null
echo "✅ Database initialized at: familyhub.db"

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
echo "   3. Visit the API documentation:"
echo "      http://localhost:8000/docs"
echo ""
echo "📊 Database:"
echo "   Location: src/backend/familyhub.db"
echo "   Type: SQLite (local file-based)"
echo ""
echo "🧪 Run tests:"
echo "   pytest -v"
echo ""
