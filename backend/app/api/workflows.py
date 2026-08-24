from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from uuid import UUID
from typing import List

from app.dependencies import get_db
from app.schemas.workflows import WorkflowStageResponse
from app.repositories import workflow_repository
from app.auth.dependencies import RequireRole

router = APIRouter(dependencies=[Depends(RequireRole(["MEMBER", "MANAGER", "ADMIN"]))])

@router.get("/", response_model=List[WorkflowStageResponse])
def list_workflows(skip: int = Query(0, ge=0), limit: int = Query(100, le=1000), db: Session = Depends(get_db)):
    return workflow_repository.get_workflow_stages(db=db, skip=skip, limit=limit)

@router.get("/{workflow_id}", response_model=WorkflowStageResponse)
def get_workflow_stage(workflow_id: UUID, db: Session = Depends(get_db)):
    stage = workflow_repository.get_workflow_stage(db, workflow_id)
    if not stage:
        raise HTTPException(status_code=404, detail="Workflow stage not found")
    return stage
