from sqlalchemy.orm import Session
from app.models.workflow_stages import WorkflowStage
from uuid import UUID

def get_workflow_stages(db: Session, skip: int = 0, limit: int = 100):
    return db.query(WorkflowStage).offset(skip).limit(limit).all()

def get_workflow_stage(db: Session, stage_id: UUID):
    return db.query(WorkflowStage).filter(WorkflowStage.id == stage_id).first()
