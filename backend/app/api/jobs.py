from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, Any
from app.workers.celery_app import celery_app
from app.auth.dependencies import RequireRole

router = APIRouter(dependencies=[Depends(RequireRole(["ADMIN"]))])

@router.get("/{task_id}")
def get_job_status(task_id: str) -> Dict[str, Any]:
    """
    Returns the status of a Celery background job.
    """
    result = celery_app.AsyncResult(task_id)
    return {
        "task_id": task_id,
        "status": result.status,
        "result": result.result if result.ready() else None
    }
