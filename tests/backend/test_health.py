"""
Tests for health check endpoint.
"""
import pytest


def test_health_check(client):
    """Test health check endpoint returns 200 OK."""
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_check_at_root(client):
    """Test health check endpoint at root path."""
    response = client.get("/health")
    assert response.status_code == 200
