from sqlalchemy.orm import Session

from app.models.analysis_report import AnalysisReport
from app.schemas.analysis_report import AnalysisReportCreate, AnalysisReportUpdate


class CRUDAnalysisReport:
    def get(self, db: Session, report_id: int) -> AnalysisReport | None:
        return db.query(AnalysisReport).filter(AnalysisReport.id == report_id).first()

    def get_multi(self, db: Session, skip: int = 0, limit: int = 100) -> list[AnalysisReport]:
        return db.query(AnalysisReport).offset(skip).limit(limit).all()

    def create(self, db: Session, obj_in: AnalysisReportCreate) -> AnalysisReport:
        db_obj = AnalysisReport(**obj_in.model_dump())
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def update(self, db: Session, db_obj: AnalysisReport, obj_in: AnalysisReportUpdate) -> AnalysisReport:
        update_data = obj_in.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_obj, field, value)
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def delete(self, db: Session, report_id: int) -> AnalysisReport | None:
        obj = db.query(AnalysisReport).filter(AnalysisReport.id == report_id).first()
        if obj:
            db.delete(obj)
            db.commit()
        return obj


crud_analysis_report = CRUDAnalysisReport()