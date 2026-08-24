from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from uuid import UUID
from typing import List

from app.dependencies import get_db
from app.auth.dependencies import RequireRole
from app.schemas.issues import IssueCreate, IssueResponse, IssueDetailResponse
from app.schemas.predictions import PredictionResponse, SimilarIssueResponse
from app.repositories import issue_repository
from app.services.inference import get_risk_prediction
from app.services.similarity import get_similar_issues
from app.services import cache

router = APIRouter(dependencies=[Depends(RequireRole(["MEMBER", "MANAGER", "ADMIN"]))])

@router.post("/", response_model=IssueResponse, dependencies=[Depends(RequireRole(["MANAGER", "ADMIN"]))])
def create_issue(issue: IssueCreate, db: Session = Depends(get_db)):
    return issue_repository.create_issue(db=db, issue=issue)

@router.get("/", response_model=List[IssueResponse])
def list_issues(skip: int = Query(0, ge=0), limit: int = Query(100, le=1000), db: Session = Depends(get_db)):
    return issue_repository.get_issues(db=db, skip=skip, limit=limit)

@router.get("/{issue_id}", response_model=IssueDetailResponse)
def get_issue_detail(issue_id: UUID, db: Session = Depends(get_db)):
    issue = issue_repository.get_issue(db, issue_id)
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")
    
    events = issue_repository.get_issue_events(db, issue_id)
    response = IssueDetailResponse.model_validate(issue)
    response.events = events
    return response

@router.get("/{issue_id}/risk", response_model=PredictionResponse)
def get_issue_risk(issue_id: UUID, db: Session = Depends(get_db)):
    # Validate issue exists
    issue = issue_repository.get_issue(db, issue_id)
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")
        
    try:
        # We need the model version to build the cache key
        # Mocking for now as we mock in inference.py
        model_version = "mock-v1" 
        cached = cache.get_cached_prediction(str(issue_id), model_version)
        if cached:
            return cached

        prediction = get_risk_prediction(db, issue_id)
        cache.set_cached_prediction(str(issue_id), model_version, prediction)
        return prediction
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Inference failed: {str(e)}")

@router.get("/{issue_id}/similar", response_model=List[SimilarIssueResponse])
def get_similar_issues_endpoint(issue_id: UUID, db: Session = Depends(get_db)):
    issue = issue_repository.get_issue(db, issue_id)
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")
    
    # Simple caching for similar issues. Using same cache module pattern.
    cache_key = f"similar:issue:{issue_id}"
    cached = cache._get_key(cache_key)
    if cached:
        return cached

    similar = get_similar_issues(db, issue_id)
    cache._set_key(cache_key, [s.model_dump() if hasattr(s, "model_dump") else s for s in similar] if isinstance(similar, list) and len(similar)>0 and hasattr(similar[0], 'model_dump') else similar, ttl_seconds=3600)
    return similar
