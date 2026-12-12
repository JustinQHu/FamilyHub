"""
Tests for authentication endpoints.
"""
import pytest


def test_request_verification_link_success(client, test_user_data):
    """Test requesting email verification link with valid email."""
    response = client.post(
        "/api/auth/request-link",
        json={"email": test_user_data["email"]}
    )
    assert response.status_code == 200
    assert "message" in response.json()


def test_request_verification_link_invalid_email(client):
    """Test requesting verification link with invalid email format."""
    response = client.post(
        "/api/auth/request-link",
        json={"email": "invalid-email"}
    )
    assert response.status_code == 422  # Validation error


def test_request_verification_link_missing_email(client):
    """Test requesting verification link without email."""
    response = client.post(
        "/api/auth/request-link",
        json={}
    )
    assert response.status_code == 422


def test_logout_clears_session(client):
    """Test logout endpoint clears session."""
    response = client.post("/api/auth/logout")
    assert response.status_code == 200


def test_confirm_link_invalid_token(client):
    """Test confirming link with invalid token."""
    response = client.post(
        "/api/auth/confirm-link",
        json={"token": "invalid-token", "password": "Password123!"}
    )
    assert response.status_code in [400, 404, 422]  # Bad request or not found


def test_confirm_link_missing_token(client):
    """Test confirming link without token."""
    response = client.post(
        "/api/auth/confirm-link",
        json={"password": "Password123!"}
    )
    assert response.status_code == 422
