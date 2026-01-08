"""
Authentication Tests
"""
import pytest
import requests
from typing import Dict, Optional


BASE_URL = "http://localhost:8000"
ADMIN_EMAIL = "admin@vulnscope.test"
ADMIN_PASSWORD = "Admin123456!"
VIEWER_EMAIL = "viewer@vulnscope.test"
VIEWER_PASSWORD = "Viewer123456!"


@pytest.fixture
def api_client():
    """Create API client session"""
    session = requests.Session()
    session.base_url = BASE_URL
    return session


def test_register_user(api_client):
    """Test user registration"""
    email = f"test-{pytest.current_time}@example.com"
    response = api_client.post(
        f"{BASE_URL}/api/v1/auth/register",
        json={
            "email": email,
            "password": ADMIN_PASSWORD,
            "full_name": "Test User"
        }
    )
    # Should succeed or return 400 if user exists
    assert response.status_code in [200, 201, 400]


def test_login_success(api_client):
    """Test successful login"""
    response = api_client.post(
        f"{BASE_URL}/api/v1/auth/login",
        json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data


def test_login_wrong_password(api_client):
    """Test login with wrong password"""
    response = api_client.post(
        f"{BASE_URL}/api/v1/auth/login",
        json={
            "email": ADMIN_EMAIL,
            "password": "WrongPassword123!"
        }
    )
    assert response.status_code == 401


def test_refresh_token(api_client):
    """Test token refresh"""
    # Login first
    login_response = api_client.post(
        f"{BASE_URL}/api/v1/auth/login",
        json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        }
    )
    assert login_response.status_code == 200
    refresh_token = login_response.json()["refresh_token"]
    
    # Refresh
    response = api_client.post(
        f"{BASE_URL}/api/v1/auth/refresh",
        json={"refresh_token": refresh_token}
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data


@pytest.fixture
def admin_token(api_client):
    """Get admin access token"""
    response = api_client.post(
        f"{BASE_URL}/api/v1/auth/login",
        json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        }
    )
    assert response.status_code == 200
    return response.json()["access_token"]


@pytest.fixture
def viewer_token(api_client):
    """Get viewer access token"""
    response = api_client.post(
        f"{BASE_URL}/api/v1/auth/login",
        json={
            "email": VIEWER_EMAIL,
            "password": VIEWER_PASSWORD
        }
    )
    assert response.status_code == 200
    return response.json()["access_token"]

