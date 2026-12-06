import csv
import io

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


def _parse_csv(content: bytes) -> list[list[str]]:
    text = content.decode("utf-8-sig")  # strip UTF-8 BOM if present
    return list(csv.reader(io.StringIO(text)))


def test_export_leads_csv(client: TestClient):
    client.post(
        "/api/v1/leads/",
        json={
            "company_name": "Export Test Co",
            "website": "https://example.com",
            "email": "info@example.com",
            "phone": "+1234567890",
            "status": "new",
        },
    )
    response = client.get("/api/v1/leads/export")
    assert response.status_code == 200
    assert response.headers["content-type"] == "text/csv; charset=utf-8"
    assert 'attachment; filename="leads.csv"' in response.headers["content-disposition"]

    rows = _parse_csv(response.content)
    assert rows[0] == ["id", "company", "website", "email", "phone", "status", "score", "created_at"]
    data_rows = [row for row in rows[1:] if row]
    assert any(row[1] == "Export Test Co" for row in data_rows)
    matched = [row for row in data_rows if row[1] == "Export Test Co"][0]
    assert matched[2] == "https://example.com"
    assert matched[3] == "info@example.com"
    assert matched[4] == "+1234567890"
    assert matched[5] == "new"


def test_export_leads_csv_filters(client: TestClient):
    client.post(
        "/api/v1/leads/",
        json={"company_name": "Filter Alpha", "status": "contacted"},
    )
    client.post(
        "/api/v1/leads/",
        json={"company_name": "Filter Beta", "status": "new"},
    )

    response = client.get("/api/v1/leads/export?status=contacted")
    assert response.status_code == 200
    rows = _parse_csv(response.content)
    companies = [row[1] for row in rows[1:] if row]
    assert "Filter Alpha" in companies
    assert "Filter Beta" not in companies

    response = client.get("/api/v1/leads/export?q=Beta")
    assert response.status_code == 200
    rows = _parse_csv(response.content)
    companies = [row[1] for row in rows[1:] if row]
    assert companies == ["Filter Beta"]