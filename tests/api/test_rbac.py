"""
RBAC (Role-Based Access Control) Tests
"""
import pytest
import requests


BASE_URL = "http://localhost:8000"
ADMIN_EMAIL = "admin@vulnscope.test"
ADMIN_PASSWORD = "Admin123456!"
VIEWER_EMAIL = "viewer@vulnscope.test"
VIEWER_PASSWORD = "Viewer123456!"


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
def viewer_token():
    """Get viewer access token"""
    response = requests.post(
        f"{BASE_URL}/api/v1/auth/login",
        json={
            "email": VIEWER_EMAIL,
            "password": VIEWER_PASSWORD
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


def test_admin_can_dismiss_finding(admin_token, workspace_id):
    """Test admin can dismiss findings"""
    if not workspace_id:
        pytest.skip("No workspace available")
    
    # Get a finding first
    response = requests.get(
        f"{BASE_URL}/api/v1/findings?workspace_id={workspace_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    
    if response.status_code == 200:
        findings = response.json()
        if findings and len(findings) > 0:
            finding_id = findings[0]["id"]
            
            # Try to dismiss
            dismiss_response = requests.post(
                f"{BASE_URL}/api/v1/findings/{finding_id}/dismiss?workspace_id={workspace_id}",
                headers={"Authorization": f"Bearer {admin_token}"},
                json={
                    "status": "dismissed",
                    "dismissal_reason": "false_positive",
                    "dismissal_notes": "Test dismissal"
                }
            )
            # Should succeed
            assert dismiss_response.status_code in [200, 201]


def test_viewer_cannot_dismiss_finding(viewer_token, workspace_id):
    """Test viewer cannot dismiss findings"""
    if not workspace_id:
        pytest.skip("No workspace available")
    
    # Get a finding first
    response = requests.get(
        f"{BASE_URL}/api/v1/findings?workspace_id={workspace_id}",
        headers={"Authorization": f"Bearer {viewer_token}"}
    )
    
    if response.status_code == 200:
        findings = response.json()
        if findings and len(findings) > 0:
            finding_id = findings[0]["id"]
            
            # Try to dismiss (should fail)
            dismiss_response = requests.post(
                f"{BASE_URL}/api/v1/findings/{finding_id}/dismiss?workspace_id={workspace_id}",
                headers={"Authorization": f"Bearer {viewer_token}"},
                json={
                    "status": "dismissed",
                    "dismissal_reason": "false_positive"
                }
            )
            # Should return 403 Forbidden
            assert dismiss_response.status_code == 403


def test_admin_can_add_analyst_notes(admin_token, workspace_id):
    """Test admin can add analyst notes"""
    if not workspace_id:
        pytest.skip("No workspace available")
    
    # Get a finding first
    response = requests.get(
        f"{BASE_URL}/api/v1/findings?workspace_id={workspace_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    
    if response.status_code == 200:
        findings = response.json()
        if findings and len(findings) > 0:
            finding_id = findings[0]["id"]
            
            # Add notes
            notes_response = requests.patch(
                f"{BASE_URL}/api/v1/findings/{finding_id}/notes?workspace_id={workspace_id}&notes=Test+note",
                headers={"Authorization": f"Bearer {admin_token}"}
            )
            # Should succeed
            assert notes_response.status_code in [200, 201]

