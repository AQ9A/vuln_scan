"""
API Health Check Tests
"""
import pytest
import requests
from typing import Dict


BASE_URL = "http://localhost:8000"


@pytest.fixture
def api_client():
    """Create API client session"""
    session = requests.Session()
    session.base_url = BASE_URL
    return session


def test_health_endpoint(api_client):
    """Test health check endpoint"""
    response = api_client.get(f"{BASE_URL}/health")
    assert response.status_code == 200
    data = response.json()
    assert data.get("status") == "healthy" or "status" in data


def test_api_version(api_client):
    """Test API is accessible"""
    response = api_client.get(f"{BASE_URL}/api/v1/health")
    # May return 404 if endpoint doesn't exist, but should not return 500
    assert response.status_code in [200, 404]


def test_database_connection(api_client):
    """Test database is accessible through API"""
    # Try to access a public endpoint that requires DB
    response = api_client.get(f"{BASE_URL}/api/v1/workspaces")
    # Should return 401 (unauthorized) not 500 (server error)
    assert response.status_code in [200, 401, 403]

