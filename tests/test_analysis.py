from fastapi.testclient import TestClient


def test_health(client: TestClient):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_report(client: TestClient):
    comp_resp = client.post(
        "/api/v1/competitors/",
        json={"company_name": "Competitor for Report"},
    )
    competitor_id = comp_resp.json()["id"]

    payload = {
        "competitor_id": competitor_id,
        "report_type": "swot",
        "summary": "Test summary",
    }
    response = client.post("/api/v1/reports/", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["competitor_id"] == competitor_id
    assert data["report_type"] == "swot"
    assert "id" in data


def test_list_reports(client: TestClient):
    response = client.get("/api/v1/reports/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_get_report(client: TestClient):
    comp_resp = client.post(
        "/api/v1/competitors/",
        json={"company_name": "Competitor for Get Report"},
    )
    competitor_id = comp_resp.json()["id"]

    create_resp = client.post(
        "/api/v1/reports/",
        json={
            "competitor_id": competitor_id,
            "report_type": "comparison",
            "summary": "Another test",
        },
    )
    report_id = create_resp.json()["id"]
    response = client.get(f"/api/v1/reports/{report_id}")
    assert response.status_code == 200
    assert response.json()["id"] == report_id