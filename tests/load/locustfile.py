from locust import HttpUser, task, between
import random
import uuid

class HandoffUser(HttpUser):
    wait_time = between(1, 3)
    
    def on_start(self):
        email = f"loadtest_{uuid.uuid4()}@example.com"
        password = "password123"
        
        res = self.client.post("/api/auth/register", json={
            "email": email,
            "password": password,
            "full_name": "Load Test User",
            "role": "MANAGER"
        })
        
        if res.status_code == 200:
            self.token = res.json()["access_token"]
        else:
            login_res = self.client.post("/api/auth/login", data={
                "username": email,
                "password": password
            })
            if login_res.status_code == 200:
                self.token = login_res.json()["access_token"]
            else:
                self.token = ""

        self.headers = {"Authorization": f"Bearer {self.token}"}
        
        issue_res = self.client.post("/api/issues/", json={
            "external_issue_id": f"TEST-{random.randint(1000, 9999)}",
            "title": "Load Test Issue",
            "description": "Just for testing",
            "current_status": "Open",
            "project_id": "TEST"
        }, headers=self.headers)
        
        if issue_res.status_code == 200:
            self.test_issue_id = issue_res.json()["id"]
        else:
            self.test_issue_id = None

    @task(3)
    def dashboard_summary(self):
        self.client.get("/api/dashboard/summary", headers=self.headers)
        
    @task(3)
    def list_issues(self):
        self.client.get("/api/issues/", headers=self.headers)

    @task(5)
    def issue_details(self):
        if self.test_issue_id:
            self.client.get(f"/api/issues/{self.test_issue_id}", headers=self.headers)

    @task(2)
    def risk_prediction(self):
        if self.test_issue_id:
            self.client.get(f"/api/issues/{self.test_issue_id}/risk", headers=self.headers)
            
    @task(1)
    def similar_issues(self):
        if self.test_issue_id:
            self.client.get(f"/api/issues/{self.test_issue_id}/similar", headers=self.headers)
