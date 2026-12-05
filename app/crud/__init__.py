from app.crud.lead import CRUDLead
from app.crud.competitor import CRUDCompetitor
from app.crud.analysis_report import CRUDAnalysisReport

lead = CRUDLead()
competitor = CRUDCompetitor()
analysis_report = CRUDAnalysisReport()

__all__ = ["lead", "competitor", "analysis_report", "CRUDLead", "CRUDCompetitor", "CRUDAnalysisReport"]