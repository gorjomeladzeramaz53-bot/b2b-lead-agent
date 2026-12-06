import csv
import io
from typing import Iterable

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.crud import lead as crud_lead
from app.models.lead import Lead
from app.schemas.lead import LeadCreate, LeadUpdate, LeadRead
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