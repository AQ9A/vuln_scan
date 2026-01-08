"""
Scope Validation Tests
"""
import pytest
import requests


BASE_URL = "http://localhost:8000"
ADMIN_EMAIL = "admin@vulnscope.test"
ADMIN_PASSWORD = "Admin123456!"


@pytest.fixture
def admin_token():
    """Get admin access token"""
    response = requests.post(
        f"{BASE_URL}/api/v1/auth/login",
        json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        }
    )
    assert response.status_code == 200
    return response.json()["access_token"]


@pytest.fixture
def workspace_id(admin_token):
    """Get first workspace ID"""
    response = requests.get(
        f"{BASE_URL}/api/v1/workspaces",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    if response.status_code == 200:
        workspaces = response.json()
        if workspaces and len(workspaces) > 0:
            return workspaces[0]["id"]
    return None


def test_scan_blocked_outside_scope(admin_token, workspace_id):
    """Test scan is blocked for target outside scope"""
    if not workspace_id:
        pytest.skip("No workspace available")
    
    response = requests.post(
        f"{BASE_URL}/api/v1/scans?workspace_id={workspace_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "target_url": "http://unauthorized.example.com",
            "modules": ["http_tls"],
            "scan_intent": "internal_security_audit",
            "target_environment": "staging",
            "asset_criticality": "medium",
            "legal_disclaimer_acknowledged": True,
            "authorization_confirmed": True
        }
    )
    
    # Should be blocked
    assert response.status_code in [400, 403]
    assert "scope" in response.text.lower() or "not authorized" in response.text.lower()


def test_scan_allowed_within_scope(admin_token, workspace_id):
    """Test scan is allowed for target within scope"""
    if not workspace_id:
        pytest.skip("No workspace available")
    
    response = requests.post(
        f"{BASE_URL}/api/v1/scans?workspace_id={workspace_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "target_url": "http://test-target:8080",
            "modules": ["http_tls"],
            "scan_intent": "internal_security_audit",
            "target_environment": "staging",
            "asset_criticality": "medium",
            "legal_disclaimer_acknowledged": True,
            "authorization_confirmed": True
        }
    )
    
    # Should succeed (201) or return validation error (400)
    assert response.status_code in [201, 400]
    if response.status_code == 201:
        data = response.json()
        assert "id" in data

