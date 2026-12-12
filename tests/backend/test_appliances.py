"""
Tests for appliances endpoint.
"""
import pytest


def test_get_appliances_requires_auth(client):
    """Test getting appliances list without authentication returns 401."""
    response = client.get("/api/appliances")
    assert response.status_code == 401


def test_get_family_appliances_requires_auth(client):
    """Test getting family appliances without authentication returns 401."""
    response = client.get("/api/family/appliances")
    assert response.status_code == 401


def test_toggle_appliance_requires_auth(client):
    """Test toggling appliance without authentication returns 401."""
    response = client.post("/api/family/appliances/1/toggle")
    assert response.status_code == 401


def test_appliances_endpoints_exist(client):
    """Test that appliances endpoints are registered and require auth."""
    # GET /api/appliances should require auth
    response = client.get("/api/appliances")
    assert response.status_code == 401
    
    # GET /api/family/appliances should require auth
    response = client.get("/api/family/appliances")
    assert response.status_code == 401
    
    # POST /api/family/appliances/{id}/toggle should require auth
    response = client.post("/api/family/appliances/1/toggle")
    assert response.status_code == 401
