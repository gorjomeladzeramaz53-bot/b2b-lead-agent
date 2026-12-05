from fastapi.testclient import TestClient


def test_create_report_from_competitor(client: TestClient):
    comp_resp = client.post(
        "/api/v1/competitors/",
        json={"company_name": "Analysis Comp", "price_range": "$$", "market_share_estimate": 25.0},
    )
    competitor_id = comp_resp.json()["id"]

    resp = client.post(f"/api/v1/reports/from-competitor/{competitor_id}")
    assert resp.status_code == 200
    data = resp.json()
    assert data["competitor_id"] == competitor_id
    assert data["report_type"] == "swot"
    assert "id" in data

    get_resp = client.get(f"/api/v1/reports/{data['id']}")
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == data["id"]


def test_compare_endpoint(client: TestClient):
    c1 = client.post(
        "/api/v1/competitors/",
        json={"company_name": "C1", "market_share_estimate": 50.0},
    ).json()["id"]
    c2 = client.post(
        "/api/v1/competitors/",
        json={"company_name": "C2", "market_share_estimate": 10.0},
    ).json()["id"]

    resp = client.post("/api/v1/reports/compare", json=[c1, c2])
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_competitors"] == 2
    assert data["summary"]["avg_market_share"] == 30.0


def test_score_lead(client: TestClient):
    create_resp = client.post(
        "/api/v1/leads/",
        json={
            "company_name": "Score Co",
            "website": "https://x.com",
            "email": "a@b.com",
            "phone": "1234567",
            "industry": "Tech",
        },
    )
    lead_id = create_resp.json()["id"]

    resp = client.post(f"/api/v1/leads/{lead_id}/score")
    assert resp.status_code == 200
    assert resp.json()["lead_score"] > 0