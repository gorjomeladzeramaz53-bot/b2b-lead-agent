from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.crud import competitor as crud_competitor
from app.schemas.competitor import CompetitorCreate, CompetitorUpdate, CompetitorRead

router = APIRouter()


@router.get("/", response_model=list[CompetitorRead])
def list_competitors(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return crud_competitor.get_multi(db, skip=skip, limit=limit)


@router.post("/", response_model=CompetitorRead)
def create_competitor(competitor_in: CompetitorCreate, db: Session = Depends(get_db)):
    return crud_competitor.create(db, competitor_in)


@router.get("/{competitor_id}", response_model=CompetitorRead)
def get_competitor(competitor_id: int, db: Session = Depends(get_db)):
    obj = crud_competitor.get(db, competitor_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Competitor not found")
    return obj


@router.put("/{competitor_id}", response_model=CompetitorRead)
def update_competitor(
    competitor_id: int, competitor_in: CompetitorUpdate, db: Session = Depends(get_db)
):
    obj = crud_competitor.get(db, competitor_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Competitor not found")
    return crud_competitor.update(db, obj, competitor_in)


@router.delete("/{competitor_id}", response_model=CompetitorRead | None)
def delete_competitor(competitor_id: int, db: Session = Depends(get_db)):
    return crud_competitor.delete(db, competitor_id)


@router.post("/{competitor_id}/analyze")
def analyze_competitor(competitor_id: int, db: Session = Depends(get_db)):
    obj = crud_competitor.get(db, competitor_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Competitor not found")
    return {
        "company_name": obj.company_name,
        "website": obj.website,
        "main_product": obj.main_product,
        "price_range": obj.price_range,
        "target_market": obj.target_market,
        "strengths": obj.strengths,
        "weaknesses": obj.weaknesses,
        "market_share_estimate": obj.market_share_estimate,
    }