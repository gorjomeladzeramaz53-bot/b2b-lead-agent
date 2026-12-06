import csv
import io
from datetime import datetime, timezone
from typing import Iterable

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.crud import lead as crud_lead
from app.crud import analysis_report as crud_report
from app.models.analysis_report import AnalysisReport
from app.models.lead import Lead
from app.schemas.lead import LeadCreate, LeadUpdate, LeadRead
from app.schemas.outreach import OutreachDraftCreate, OutreachDraftRead
from app.services.outreach import generate_outreach_draft
from app.services.scraper import extract_company_info

router = APIRouter()

EXPORT_FIELDNAMES = ["id", "company", "website", "email", "phone", "status", "score", "created_at"]


@router.get("/", response_model=list[LeadRead])
def list_leads(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return crud_lead.get_multi(db, skip=skip, limit=limit)


@router.post("/", response_model=LeadRead)
def create_lead(lead_in: LeadCreate, db: Session = Depends(get_db)):
    return crud_lead.create(db, lead_in)


@router.get("/export")
def export_leads(
    db: Session = Depends(get_db),
    status: str | None = None,
    search: str | None = None,
    q: str | None = None,
):
    """Export leads as CSV. Supports optional `status` and `search`/`q` filters."""
    query = db.query(Lead)
    if status:
        query = query.filter(Lead.status == status)
    term = search or q
    if term:
        like = f"%{term.strip()}%"
        query = query.filter(
            or_(
                Lead.company_name.ilike(like),
                Lead.website.ilike(like),
                Lead.email.ilike(like),
                Lead.phone.ilike(like),
            )
        )
    leads = query.order_by(Lead.id.asc()).all()

    def iter_csv() -> Iterable[str]:
        # UTF-8 BOM so Excel opens Georgian/UTF-8 text cleanly (utf-8-sig).
        yield "\ufeff"
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=EXPORT_FIELDNAMES)
        writer.writeheader()
        yield buf.getvalue()
        buf.seek(0)
        buf.truncate(0)
        for lead in leads:
            writer.writerow(
                {
                    "id": lead.id,
                    "company": lead.company_name,
                    "website": lead.website or "",
                    "email": lead.email or "",
                    "phone": lead.phone or "",
                    "status": lead.status,
                    "score": lead.lead_score,
                    "created_at": lead.created_at.isoformat()
                    if lead.created_at
                    else "",
                }
            )
            yield buf.getvalue()
            buf.seek(0)
            buf.truncate(0)

    return StreamingResponse(
        iter_csv(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="leads.csv"'},
    )


@router.post("/import")
async def import_leads_csv(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """Import leads from a CSV file.

    Accepted columns: company/company_name (required), website, email, phone,
    status, score. Missing optional columns use defaults. Invalid rows are
    skipped and reported; valid rows are still imported.
    """
    raw = await file.read()
    if not raw:
        return {"imported": 0, "skipped": 0, "errors": []}

    text = raw.decode("utf-8-sig")  # strip UTF-8 BOM if present
    reader = csv.DictReader(io.StringIO(text))

    imported = 0
    skipped = 0
    errors: list[dict[str, object]] = []

    for idx, row in enumerate(reader, start=2):  # header is line 1
        # Normalize header names (strip + lowercase).
        norm: dict[str, str] = {}
        for key, value in row.items():
            if key is None:
                continue
            nkey = key.strip().lower()
            norm[nkey] = (value or "").strip()

        # Skip fully empty rows.
        if not any(norm.values()):
            skipped += 1
            continue

        company_name = norm.get("company_name") or norm.get("company")
        if not company_name:
            skipped += 1
            errors.append({"row": idx, "reason": "missing company_name/company"})
            continue

        website = norm.get("website") or None
        email = norm.get("email") or None
        phone = norm.get("phone") or None
        status = norm.get("status") or "new"

        score_raw = norm.get("score") or "0"
        try:
            score = int(float(score_raw)) if score_raw else 0
        except (TypeError, ValueError):
            score = 0

        try:
            lead_in = LeadCreate(
                company_name=company_name,
                website=website,
                email=email,
                phone=phone,
                status=status,
                lead_score=score,
            )
        except Exception as exc:  # pydantic validation (e.g. bad email)
            skipped += 1
            errors.append({"row": idx, "reason": str(exc)})
            continue

        try:
            crud_lead.create(db, lead_in)
            imported += 1
        except Exception as exc:  # db-level failure
            skipped += 1
            errors.append({"row": idx, "reason": str(exc)})

    return {
        "imported": imported,
        "skipped": skipped,
        "errors": errors,
    }


@router.get("/{lead_id}", response_model=LeadRead)
def get_lead(lead_id: int, db: Session = Depends(get_db)):
    obj = crud_lead.get(db, lead_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Lead not found")
    return obj


@router.put("/{lead_id}", response_model=LeadRead)
def update_lead(lead_id: int, lead_in: LeadUpdate, db: Session = Depends(get_db)):
    obj = crud_lead.get(db, lead_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Lead not found")
    return crud_lead.update(db, obj, lead_in)


@router.delete("/{lead_id}", response_model=LeadRead | None)
def delete_lead(lead_id: int, db: Session = Depends(get_db)):
    return crud_lead.delete(db, lead_id)


@router.post("/{lead_id}/score", response_model=LeadRead)
def score_lead(lead_id: int, db: Session = Depends(get_db)):
    obj = crud_lead.score_lead(db, lead_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Lead not found")
    return obj


@router.post("/{lead_id}/outreach-draft", response_model=OutreachDraftRead)
def create_outreach_draft(
    lead_id: int,
    draft_in: OutreachDraftCreate = OutreachDraftCreate(),
    db: Session = Depends(get_db),
):
    """Generate a personalized B2B outreach email draft (subject + body).

    The draft is personalized with the lead's details and, when a SWOT report
    (and its linked competitor) is available, references relevant competitor
    insights. No email is sent automatically.
    """
    lead = crud_lead.get(db, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    report = None
    if draft_in.report_id is not None:
        report = crud_report.get(db, draft_in.report_id)
        if not report:
            raise HTTPException(status_code=404, detail="Report not found")
    elif draft_in.competitor_id is not None:
        report = (
            db.query(AnalysisReport)
            .filter(
                AnalysisReport.competitor_id == draft_in.competitor_id,
                AnalysisReport.report_type == "swot",
            )
            .order_by(AnalysisReport.created_at.desc())
            .first()
        )
    else:
        report = (
            db.query(AnalysisReport)
            .filter(
                AnalysisReport.lead_id == lead_id,
                AnalysisReport.report_type == "swot",
            )
            .order_by(AnalysisReport.created_at.desc())
            .first()
        )

    draft = generate_outreach_draft(lead, report)

    return OutreachDraftRead(
        subject=draft["subject"],
        body=draft["body"],
        lead_id=lead.id,
        report_id=report.id if report else None,
        competitor_id=draft_in.competitor_id,
        generated_at=datetime.now(timezone.utc),
    )


@router.post("/scrape")
def scrape_lead(url: str, db: Session = Depends(get_db)):
    info = extract_company_info(url)
    created = False
    lead_obj = None
    if info.get("company_name"):
        lead_in = LeadCreate(
            company_name=info["company_name"],
            website=info.get("url"),
            email=info["emails"][0] if info.get("emails") else None,
            phone=info["phones"][0] if info.get("phones") else None,
            source_url=info.get("url"),
        )
        lead_obj = crud_lead.create(db, lead_in)
        created = True
    return {"scraped": info, "created": created, "lead": lead_obj}