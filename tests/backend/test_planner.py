"""
Tests for activity planner endpoints.
"""
import pytest


def test_get_planner_unauthenticated(client):
    """Test getting planner without authentication returns 401."""
    response = client.get("/api/planner")
    assert response.status_code == 401


def test_get_planner_requires_auth(client):
    """Test that planner endpoint requires authentication."""
    response = client.get("/api/planner")
    assert response.status_code == 401


def test_update_planner_unauthenticated(client):
    """Test updating planner without authentication returns 401."""
    response = client.put(
        "/api/planner",
        json={"activities": []}
    )
    assert response.status_code == 401


def test_planner_endpoint_exists(client):
    """Test that planner endpoint is registered and requires auth."""
    # GET should require auth
    response = client.get("/api/planner")
    assert response.status_code == 401
    
    # PUT should require auth
    response = client.put("/api/planner", json={})
    assert response.status_code == 401
