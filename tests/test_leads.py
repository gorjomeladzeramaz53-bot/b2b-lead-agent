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


# --- score reasoning tests ---

def test_compute_score_breakdown():
    from app.models.lead import Lead
    from app.crud.lead import compute_score_breakdown, compute_lead_score

    full = Lead(
        company_name="Acme",
        website="https://acme.com",
        email="a@acme.com",
        phone="123",
        industry="Tech",
        source_url="x",
        address="y",
    )
    breakdown = compute_score_breakdown(full)
    assert compute_lead_score(full) == 100  # 5+20+25+15+15+10+10
    assert sum(b["points"] for b in breakdown) == 100
    assert all(b["present"] for b in breakdown)

    sparse = Lead(company_name="Only")
    b2 = compute_score_breakdown(sparse)
    assert compute_lead_score(sparse) == 5
    assert b2[0] == {"factor": "Company name", "present": True, "points": 5}
    assert all(not b["present"] for b in b2[1:])


def test_format_score_reason():
    from app.models.lead import Lead
    from app.crud.lead import format_score_reason

    lead = Lead(company_name="Acme", website="https://acme.com")
    reason = format_score_reason(lead)
    assert reason == "Score 25: Company name (+5), Website (+20)."


def test_lead_read_includes_score_reason(client: TestClient):
    resp = client.post(
        "/api/v1/leads/",
        json={"company_name": "Reason Co", "website": "https://example.com", "email": "x@y.com"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "score_reason" in data
    assert data["score_reason"] is not None
    assert "Company name" in data["score_reason"]
    assert "Website" in data["score_reason"]
    assert "Email" in data["score_reason"]

    # score value itself is unchanged (score is only computed on demand via /score)
    assert data["lead_score"] == 0
    # but score_reason is computed live from attributes: 5+20+25 = 50
    assert data["score_reason"] == "Score 50: Company name (+5), Website (+20), Email (+25)."


# --- outreach draft tests ---

def test_outreach_draft_lead_only(client: TestClient):
    create_resp = client.post(
        "/api/v1/leads/",
        json={"company_name": "Draft Co", "website": "https://draft.com", "email": "d@draft.com", "industry": "Tech"},
    )
    assert create_resp.status_code == 200
    lead_id = create_resp.json()["id"]

    d = client.post(f"/api/v1/leads/{lead_id}/outreach-draft")
    assert d.status_code == 200
    data = d.json()
    assert data["lead_id"] == lead_id
    assert data["report_id"] is None
    assert data["competitor_id"] is None
    assert data["subject"]
    assert data["body"]
    assert "Draft Co" in data["body"]


def test_outreach_draft_lead_not_found(client: TestClient):
    d = client.post("/api/v1/leads/99999/outreach-draft")
    assert d.status_code == 404


def test_outreach_draft_with_swot(client: TestClient):
    comp = client.post(
        "/api/v1/competitors/",
        json={"company_name": "Rival Co", "main_product": "Widget", "weaknesses": "Slow support", "price_range": "$$"},
    ).json()
    lead = client.post(
        "/api/v1/leads/",
        json={"company_name": "Target Co", "website": "https://target.com"},
    ).json()
    rep = client.post(
        "/api/v1/reports/",
        json={
            "competitor_id": comp["id"],
            "lead_id": lead["id"],
            "report_type": "swot",
            "summary": "SWOT summary",
            "key_findings": "finding",
            "recommendations": "recommend",
        },
    ).json()

    d = client.post(f"/api/v1/leads/{lead['id']}/outreach-draft")
    assert d.status_code == 200
    data = d.json()
    assert data["lead_id"] == lead["id"]
    assert data["report_id"] == rep["id"]
    assert data["subject"]
    assert data["body"]
    # SWOT/competitor insights should be reflected in the draft
    assert "Rival Co" in data["body"] or "Widget" in data["body"]


# --- CSV import tests ---

def _make_csv(rows: list[dict[str, str]], bom: bool = False) -> bytes:
    import io as _io
    buf = _io.StringIO()
    if rows:
        # Union of all keys so rows with differing columns still write a valid CSV.
        fieldnames = []
        for row in rows:
            for k in row:
                if k not in fieldnames:
                    fieldnames.append(k)
        writer = csv.DictWriter(buf, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    data = buf.getvalue()
    return ("\ufeff" + data).encode("utf-8") if bom else data.encode("utf-8")


def test_import_leads_csv(client: TestClient):
    content = _make_csv([
        {"company": "Import Co A", "website": "https://a.com", "email": "a@a.com", "phone": "111", "status": "new", "score": "10"},
        {"company_name": "Import Co B", "website": "https://b.com", "email": "b@b.com", "status": "contacted"},
    ])
    response = client.post(
        "/api/v1/leads/import",
        files={"file": ("leads.csv", content, "text/csv")},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["imported"] == 2
    assert data["skipped"] == 0
    assert data["errors"] == []

    # Verify leads were actually created.
    list_resp = client.get("/api/v1/leads/")
    companies = [l["company_name"] for l in list_resp.json()]
    assert "Import Co A" in companies
    assert "Import Co B" in companies


def test_import_leads_csv_missing_optional_columns(client: TestClient):
    content = _make_csv([
        {"company_name": "Minimal Co"},
        {"company": "Also Minimal"},
    ])
    response = client.post(
        "/api/v1/leads/import",
        files={"file": ("leads.csv", content, "text/csv")},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["imported"] == 2
    assert data["skipped"] == 0


def test_import_leads_csv_utf8_bom(client: TestClient):
    geo_name = "Tbilisi Tech LLC"
    content = _make_csv([
        {"company_name": geo_name, "email": "geo@example.com"},
    ], bom=True)
    response = client.post(
        "/api/v1/leads/import",
        files={"file": ("leads.csv", content, "text/csv")},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["imported"] == 1, data

    list_resp = client.get("/api/v1/leads/")
    companies = [l["company_name"] for l in list_resp.json()]
    assert geo_name in companies


def test_import_leads_csv_skips_invalid_rows(client: TestClient):
    content = _make_csv([
        {"company_name": "Valid Co", "email": "ok@example.com"},
        {},  # fully empty row -> skipped
        {"company_name": "", "email": "blank@example.com"},  # missing company -> skipped + error
        {"company_name": "Bad Email Co", "email": "not-an-email"},  # invalid email -> skipped + error
    ])
    response = client.post(
        "/api/v1/leads/import",
        files={"file": ("leads.csv", content, "text/csv")},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["imported"] == 1, data
    assert data["skipped"] >= 2  # empty row + missing company + bad email
    assert len(data["errors"]) == 2  # missing company + bad email
    reasons = [e["reason"] for e in data["errors"]]
    assert any("missing company_name/company" in r for r in reasons)
    assert any("email" in r.lower() for r in reasons)
