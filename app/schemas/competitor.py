from datetime import datetime
from pydantic import BaseModel, ConfigDict


class CompetitorBase(BaseModel):
    company_name: str
    website: str | None = None
    main_product: str | None = None
    price_range: str | None = None
    target_market: str | None = None
    strengths: str | None = None
    weaknesses: str | None = None
    market_share_estimate: float | None = None


class CompetitorCreate(CompetitorBase):
    pass


class CompetitorUpdate(CompetitorBase):
    company_name: str | None = None


class CompetitorRead(CompetitorBase):
    id: int
    last_analyzed_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)