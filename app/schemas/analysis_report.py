from datetime import datetime
from pydantic import BaseModel, ConfigDict


class AnalysisReportBase(BaseModel):
    competitor_id: int
    lead_id: int | None = None
    report_type: str
    summary: str | None = None
    key_findings: str | None = None
    recommendations: str | None = None
    file_path: str | None = None


class AnalysisReportCreate(AnalysisReportBase):
    pass


class AnalysisReportUpdate(AnalysisReportBase):
    competitor_id: int | None = None


class AnalysisReportRead(AnalysisReportBase):
    id: int
    created_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)