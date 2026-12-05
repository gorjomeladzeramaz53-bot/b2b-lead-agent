from fastapi.testclient import TestClient


def test_health(client: TestClient):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_competitor(client: TestClient):
    payload = {
        "company_name": "Competitor A",
        "website": "https://comp-a.com",
        "main_product": "Product X",
    }
    response = client.post("/api/v1/competitors/", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["company_name"] == "Competitor A"
    assert "id" in data


def test_list_competitors(client: TestClient):
    response = client.get("/api/v1/competitors/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_get_competitor(client: TestClient):
    create_resp = client.post(
        "/api/v1/competitors/",
        json={"company_name": "Get Competitor Co"},
    )
    competitor_id = create_resp.json()["id"]
    response = client.get(f"/api/v1/competitors/{competitor_id}")
    assert response.status_code == 200
    assert response.json()["id"] == competitor_id