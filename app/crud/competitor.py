from sqlalchemy.orm import Session

from app.models.competitor import Competitor
from app.schemas.competitor import CompetitorCreate, CompetitorUpdate


class CRUDCompetitor:
    def get(self, db: Session, competitor_id: int) -> Competitor | None:
        return db.query(Competitor).filter(Competitor.id == competitor_id).first()

    def get_multi(self, db: Session, skip: int = 0, limit: int = 100) -> list[Competitor]:
        return db.query(Competitor).offset(skip).limit(limit).all()

    def create(self, db: Session, obj_in: CompetitorCreate) -> Competitor:
        db_obj = Competitor(**obj_in.model_dump())
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def update(self, db: Session, db_obj: Competitor, obj_in: CompetitorUpdate) -> Competitor:
        update_data = obj_in.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_obj, field, value)
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def delete(self, db: Session, competitor_id: int) -> Competitor | None:
        obj = db.query(Competitor).filter(Competitor.id == competitor_id).first()
        if obj:
            db.delete(obj)
            db.commit()
        return obj


crud_competitor = CRUDCompetitor()