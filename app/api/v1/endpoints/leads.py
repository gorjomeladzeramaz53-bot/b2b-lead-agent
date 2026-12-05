from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.crud import lead as crud_lead
from app.schemas.lead import LeadCreate, LeadUpdate, LeadRead
from app.services.scraper import extract_company_info
from app.services.report_generator import export_to_csv

router = APIRouter()


@router.get("/", response_model=list[LeadRead])
def list_leads(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return crud_lead.get_multi(db, skip=skip, limit=limit)


@router.post("/", response_model=LeadRead)
def create_lead(lead_in: LeadCreate, db: Session = Depends(get_db)):
    return crud_lead.create(db, lead_in)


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


@router.get("/export")
def export_leads(db: Session = Depends(get_db)):
    leads = crud_lead.get_multi(db)
    rows = [LeadRead.model_validate(l).model_dump() for l in leads]
    filename = "leads_export.csv"
    export_to_csv(rows, filename)
    return {"file": filename, "count": len(rows)}