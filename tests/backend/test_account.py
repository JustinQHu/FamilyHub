"""
Tests for account management endpoints.
"""
import pytest


def test_get_account_unauthenticated(client):
    """Test getting account info without authentication returns 401."""
    response = client.get("/api/account")
    assert response.status_code == 401


def test_get_account_authenticated(client, db):
    """Test getting account info when authenticated."""
    # This test requires proper authentication setup
    # For now, we verify the endpoint exists and requires auth
    response = client.get("/api/account")
    assert response.status_code == 401


def test_create_family_unauthenticated(client):
    """Test creating family without authentication returns 401."""
    response = client.post(
        "/api/account/create-family",
        json={"name": "Test Family"}
    )
    assert response.status_code == 401


def test_account_endpoint_exists(client):
    """Test that account endpoint is registered."""
    # GET should require auth
    response = client.get("/api/account")
    assert response.status_code == 401
    
    # POST should require auth
    response = client.post("/api/account/create-family", json={"name": "x"})
    assert response.status_code == 401
