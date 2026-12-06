from sqlalchemy import Column, Integer, String, Text, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.models.base import Base


class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)
    company_name = Column(String, nullable=False)
    website = Column(String, nullable=True)
    email = Column(String, nullable=True)
    phone = Column(String, nullable=True)
    address = Column(String, nullable=True)
    industry = Column(String, nullable=True)
    source_url = Column(String, nullable=True)
    lead_score = Column(Integer, default=0, nullable=True)
    status = Column(String, default="new", nullable=False)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    reports = relationship("AnalysisReport", back_populates="lead")

    @property
    def score_reason(self) -> str:
        """Human-readable breakdown of how lead_score was computed (not persisted)."""
        from app.crud.lead import format_score_reason

        return format_score_reason(self)