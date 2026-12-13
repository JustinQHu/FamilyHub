"""
Pytest configuration and fixtures for backend tests.
"""
import sys
import os


def pytest_configure(config):
    """Configure pytest before test collection."""
    # Set testing mode BEFORE collecting tests
    os.environ["TESTING"] = "true"
    # Use a file-based SQLite for testing instead of in-memory
    # This avoids database isolation issues
    os.environ["DATABASE_URL"] = "sqlite:///test_familyhub.db"
    
    # Add backend to path
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../src/backend'))


import pytest
import os as _os


SQLALCHEMY_DATABASE_URL = "sqlite:///test_familyhub.db"


@pytest.fixture(scope="function", autouse=True)
def cleanup_test_db():
    """Clean up test database before each test."""
    # This runs before the test
    yield
    # This runs after the test - could add cleanup here if needed


@pytest.fixture(scope="function")
def db_engine():
    """Create a fresh database engine for each test."""
    from sqlalchemy import create_engine
    from app.models import Base
    
    # Use the test database URL
    test_db_path = "sqlite:///test_familyhub_fixture.db"
    engine = create_engine(
        test_db_path, 
        connect_args={"check_same_thread": False}
    )
    # Create all tables
    Base.metadata.create_all(bind=engine)
    yield engine
    # Cleanup
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def db_session(db_engine):
    """Create a fresh database session for each test."""
    from sqlalchemy.orm import sessionmaker
    
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=db_engine)
    db = TestingSessionLocal()
    yield db
    db.close()


@pytest.fixture(scope="function")
def db(db_session):
    """Alias for db_session for backward compatibility."""
    return db_session


@pytest.fixture(scope="function")
def client(db_session):
    """Create a test client with the test database."""
    from fastapi.testclient import TestClient
    from app.database import get_db
    from app.main import app
    from app.config import settings
    from app.utils.rate_limit import limiter

    # Rate limits are per-IP and shared across tests; they are not what these tests exercise
    limiter.enabled = False
    # Override get_db to use test session
    def override_get_db():
        try:
            yield db_session
        finally:
            pass
    
    app.dependency_overrides[get_db] = override_get_db
    
    # Create test client
    original_key = settings.BACKEND_API_KEY
    settings.BACKEND_API_KEY = "test-backend-api-key"
    try:
        with TestClient(app, headers={"X-FamilyHub-API-Key": settings.BACKEND_API_KEY}) as test_client:
            yield test_client
    finally:
        settings.BACKEND_API_KEY = original_key
        app.dependency_overrides.clear()


@pytest.fixture
def test_user_data():
    """Sample user data for tests."""
    return {
        "email": "test@example.com",
        "password": "TestPassword123!"
    }


@pytest.fixture
def test_family_data():
    """Sample family data for tests."""
    return {
        "name": "Test Family",
        "description": "A test family for unit tests"
    }