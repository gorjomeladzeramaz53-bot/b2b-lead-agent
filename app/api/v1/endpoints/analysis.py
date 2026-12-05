from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.crud import analysis_report as crud_report
from app.crud import competitor as crud_competitor
from app.schemas.analysis_report import (
    AnalysisReportCreate,
    AnalysisReportRead,
)
from app.services.competitor_analyzer import build_swot_summary, compare_competitors

router = APIRouter()


@router.get("/", response_model=list[AnalysisReportRead])
def list_reports(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return crud_report.get_multi(db, skip=skip, limit=limit)


@router.post("/", response_model=AnalysisReportRead)
def create_report(report_in: AnalysisReportCreate, db: Session = Depends(get_db)):
    return crud_report.create(db, report_in)


@router.post("/from-competitor/{competitor_id}", response_model=AnalysisReportRead)
def create_report_from_competitor(
    competitor_id: int, db: Session = Depends(get_db)
):
    comp = crud_competitor.get(db, competitor_id)
    if not comp:
        raise HTTPException(status_code=404, detail="Competitor not found")

    swot = build_swot_summary(
        {
            "company_name": comp.company_name,
            "website": comp.website,
            "main_product": comp.main_product,
            "price_range": comp.price_range,
            "target_market": comp.target_market,
            "strengths": comp.strengths,
            "weaknesses": comp.weaknesses,
            "market_share_estimate": comp.market_share_estimate,
        }
    )

    report_in = AnalysisReportCreate(
        competitor_id=competitor_id,
        report_type="swot",
        summary=f"Strengths: {swot['strengths']}. Weaknesses: {swot['weaknesses']}.",
        key_findings="; ".join(swot["opportunities"]),
        recommendations="; ".join(swot["threats"]),
    )
    return crud_report.create(db, report_in)


@router.get("/{report_id}", response_model=AnalysisReportRead)
def get_report(report_id: int, db: Session = Depends(get_db)):
    obj = crud_report.get(db, report_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Report not found")
    return obj


@router.post("/compare")
def compare_reports(competitor_ids: list[int] = Body(...), db: Session = Depends(get_db)):
    competitors = []
    for cid in competitor_ids:
        c = crud_competitor.get(db, cid)
        if c:
            competitors.append(
                {
                    "company_name": c.company_name,
                    "website": c.website,
                    "main_product": c.main_product,
                    "price_range": c.price_range,
                    "target_market": c.target_market,
                    "strengths": c.strengths,
                    "weaknesses": c.weaknesses,
                    "market_share_estimate": c.market_share_estimate,
                }
            )
    return compare_competitors(competitors)