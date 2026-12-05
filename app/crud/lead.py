from sqlalchemy.orm import Session

from app.models.lead import Lead
from app.schemas.lead import LeadCreate, LeadUpdate


class CRUDLead:
    def get(self, db: Session, lead_id: int) -> Lead | None:
        return db.query(Lead).filter(Lead.id == lead_id).first()

    def get_multi(self, db: Session, skip: int = 0, limit: int = 100) -> list[Lead]:
        return db.query(Lead).offset(skip).limit(limit).all()

    def create(self, db: Session, obj_in: LeadCreate) -> Lead:
        db_obj = Lead(**obj_in.model_dump())
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def update(self, db: Session, db_obj: Lead, obj_in: LeadUpdate) -> Lead:
        update_data = obj_in.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_obj, field, value)
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def delete(self, db: Session, lead_id: int) -> Lead | None:
        obj = db.query(Lead).filter(Lead.id == lead_id).first()
        if obj:
            db.delete(obj)
            db.commit()
        return obj

    def score_lead(self, db: Session, lead_id: int) -> Lead | None:
        """Compute a simple lead score and persist it."""
        obj = self.get(db, lead_id)
        if not obj:
            return None
        obj.lead_score = compute_lead_score(obj)
        db.add(obj)
        db.commit()
        db.refresh(obj)
        return obj


def compute_lead_score(lead: Lead) -> int:
    """Heuristic 0-100 score based on populated lead fields."""
    score = 0
    if lead.company_name:
        score += 5
    if lead.website:
        score += 20
    if lead.email:
        score += 25
    if lead.phone:
        score += 15
    if lead.industry:
        score += 15
    if lead.source_url:
        score += 10
    if lead.address:
        score += 10
    return min(score, 100)


crud_lead = CRUDLead()