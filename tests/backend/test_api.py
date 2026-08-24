import pytest

def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_get_dashboard_summary(client, auth_headers):
    # Use auth_headers fixture from conftest
    response = client.get("/api/dashboard/summary", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "total_issues" in data
    assert "active_issues" in data
    assert "at_risk_issues" in data

def test_create_issue_requires_manager(client):
    from app.auth.security import create_access_token
    token_member = create_access_token(data={"sub": "test", "role": "MEMBER"})
    response = client.post("/api/issues/", headers={"Authorization": f"Bearer {token_member}"}, json={
        "external_issue_id": "TEST-1",
        "title": "Test Issue",
        "description": "Desc",
        "current_status": "Open",
        "project_id": "PROJ"
    })
    assert response.status_code == 403
    
    token_manager = create_access_token(data={"sub": "test", "role": "MANAGER"})
    response2 = client.post("/api/issues/", headers={"Authorization": f"Bearer {token_manager}"}, json={
        "external_issue_id": "TEST-1",
        "title": "Test Issue",
        "description": "Desc",
        "current_status": "Open",
        "project_id": "PROJ"
    })
    assert response2.status_code == 200
    data = response2.json()
    assert data["external_issue_id"] == "TEST-1"
