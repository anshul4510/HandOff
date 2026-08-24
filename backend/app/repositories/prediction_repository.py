from sqlalchemy.orm import Session
from uuid import UUID
from app.models.predictions import Prediction

def create_prediction(db: Session, prediction_data: dict):
    db_pred = Prediction(**prediction_data)
    db.add(db_pred)
    db.commit()
    db.refresh(db_pred)
    return db_pred
