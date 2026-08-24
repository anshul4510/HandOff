from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.dependencies import get_db
from app.schemas.analytics import DashboardSummary
from app.services import analytics, cache
from app.auth.dependencies import RequireRole

router = APIRouter(dependencies=[Depends(RequireRole(["MEMBER", "MANAGER", "ADMIN"]))])

@router.get("/summary", response_model=DashboardSummary)
def get_dashboard_summary(db: Session = Depends(get_db)):
    cached = cache.get_cached_dashboard_summary()
    if cached:
        return cached
    stats = analytics.get_summary(db)
    cache.set_cached_dashboard_summary(stats.model_dump() if hasattr(stats, "model_dump") else stats)
    return stats
