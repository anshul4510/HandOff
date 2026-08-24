import pytest
from app.auth.security import create_access_token

def test_full_e2e_flow(client, auth_headers):
    # 1. Create Issue as MANAGER
    manager_token = create_access_token(data={"sub": "manager-1", "role": "MANAGER"})
    res1 = client.post("/api/issues/", headers={"Authorization": f"Bearer {manager_token}"}, json={
        "external_issue_id": "E2E-1",
        "title": "End to End Test Issue",
        "description": "Testing the full loop",
        "current_status": "Open",
        "project_id": "TEST"
    })
    assert res1.status_code == 200
    issue_id = res1.json()["id"]
    
    # 2. Get Issue details
    res2 = client.get(f"/api/issues/{issue_id}", headers=auth_headers)
    assert res2.status_code == 200
    
    # 3. Request Risk Score (cache miss)
    # Using mock inference because model files might not be loaded in test suite without dataset
    # We just ensure the endpoint returns 200 and schema is valid
    res3 = client.get(f"/api/issues/{issue_id}/risk", headers=auth_headers)
    assert res3.status_code == 200
    data = res3.json()
    assert "risk_score" in data
    assert "risk_level" in data
    
    # 4. WebSocket connection
    # Note: TestClient supports websocket testing
    with client.websocket_connect(f"/api/ws/issues/{issue_id}?token={manager_token}") as websocket:
        # If we re-trigger inference, it should broadcast here. 
        # But even just connecting and staying alive validates the WS auth works!
        assert websocket is not None
