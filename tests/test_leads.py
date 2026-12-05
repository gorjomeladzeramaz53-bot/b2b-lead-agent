from fastapi.testclient import TestClient


def test_health(client: TestClient):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_lead(client: TestClient):
    payload = {
        "company_name": "Test Company",
        "website": "https://example.com",
        "email": "info@example.com",
        "status": "new",
    }
    response = client.post("/api/v1/leads/", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["company_name"] == "Test Company"
    assert "id" in data


def test_list_leads(client: TestClient):
    response = client.get("/api/v1/leads/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_get_lead(client: TestClient):
    create_resp = client.post(
        "/api/v1/leads/",
        json={"company_name": "Get Lead Co", "status": "new"},
    )
    lead_id = create_resp.json()["id"]
    response = client.get(f"/api/v1/leads/{lead_id}")
    assert response.status_code == 200
    assert response.json()["id"] == lead_id