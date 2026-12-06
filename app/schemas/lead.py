from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr


class LeadBase(BaseModel):
    company_name: str
    website: str | None = None
    email: EmailStr | None = None
    phone: str | None = None
    address: str | None = None
    industry: str | None = None
    source_url: str | None = None
    lead_score: int | None = 0
    status: str | None = "new"
    notes: str | None = None


class LeadCreate(LeadBase):
    pass


class LeadUpdate(LeadBase):
    company_name: str | None = None


class LeadRead(LeadBase):
    id: int
    created_at: datetime | None = None
    updated_at: datetime | None = None
    score_reason: str | None = None

    model_config = ConfigDict(from_attributes=True)