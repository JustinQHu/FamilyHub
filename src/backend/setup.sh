#!/bin/bash

# FamilyHub FastAPI Backend Setup Script

echo "🚀 FamilyHub FastAPI Backend Setup"
echo "===================================="
echo ""

cd backend

# Check Python version
python_version=$(python --version)
echo "✅ Python $python_version"

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python -m venv venv
fi

# Activate virtual environment
source venv/bin/activate 2>/dev/null || . venv/Scripts/activate 2>/dev/null
echo "✅ Virtual environment activated"

# Install dependencies
echo "📦 Installing Python dependencies..."
pip install -q -r requirements.txt
echo "✅ Dependencies installed"

# Create .env if it doesn't exist
if [ ! -f ".env" ]; then
    echo "📄 Creating .env from template..."
    cp .env.example .env
    echo "✅ .env created (edit with your settings)"
fi

# Initialize database
echo "🗄️  Initializing database..."
python -c "from app.database import init_db; init_db(); print('✅ Database initialized')"

echo ""
echo "✅ Setup complete!"
echo ""
echo "To start the development server, run:"
echo "  cd backend"
echo "  source venv/bin/activate  # or: venv\\Scripts\\activate on Windows"
echo "  uvicorn app.main:app --reload"
echo ""
echo "Set BACKEND_API_KEY in .env and in the local Vite server environment."
echo "With Vite running, visit http://localhost:5173/docs for API documentation."
echo ""
