from datetime import datetime
from pydantic import BaseModel, ConfigDict


class OutreachDraftCreate(BaseModel):
    """Input for generating a lead outreach draft.

    Either `report_id` or `competitor_id` may be supplied to anchor the draft
    to a SWOT/competitor insight. When omitted, the draft falls back to
    lead-only personalization.
    """

    report_id: int | None = None
    competitor_id: int | None = None


class OutreachDraftRead(BaseModel):
    subject: str
    body: str
    lead_id: int
    report_id: int | None = None
    competitor_id: int | None = None
    generated_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)
