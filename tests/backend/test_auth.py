import pytest
from app.auth.security import create_access_token

def test_auth_requires_token(client):
    response = client.get("/api/dashboard/summary")
    # Should be rejected because no token provided
    assert response.status_code == 401

def test_auth_valid_token(client, db_session):
    token = create_access_token(data={"sub": "test-id", "role": "MEMBER"})
    response = client.get("/api/dashboard/summary", headers={"Authorization": f"Bearer {token}"})
    # Will likely return 500 or 200 depending on if DB is empty, but NOT 401/403
    assert response.status_code != 401
    assert response.status_code != 403

def test_auth_role_restriction(client, db_session):
    # Route requires ADMIN
    token_member = create_access_token(data={"sub": "test-id", "role": "MEMBER"})
    response = client.get("/api/jobs/some-task-id", headers={"Authorization": f"Bearer {token_member}"})
    assert response.status_code == 403 # Forbidden
    
    token_admin = create_access_token(data={"sub": "admin-id", "role": "ADMIN"})
    response2 = client.get("/api/jobs/some-task-id", headers={"Authorization": f"Bearer {token_admin}"})
    assert response2.status_code != 403
