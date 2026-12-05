from fastapi import APIRouter

from app.api.v1.endpoints import analysis, competitors, leads, scraping

api_router = APIRouter()

api_router.include_router(leads.router, prefix="/leads", tags=["leads"])
api_router.include_router(competitors.router, prefix="/competitors", tags=["competitors"])
api_router.include_router(analysis.router, prefix="/reports", tags=["reports"])
api_router.include_router(scraping.router, prefix="/scraping", tags=["scraping"])