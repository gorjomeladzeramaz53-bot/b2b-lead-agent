from fastapi import APIRouter

from app.services.scraper import extract_company_info

router = APIRouter()


@router.post("/website")
def scrape_website(url: str):
    return extract_company_info(url)