from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List

from app.dependencies import get_db
from app.auth.dependencies import RequireRole
from app.schemas.analytics import BottleneckStat, ResolutionTimeStat
from app.services import analytics, cache

router = APIRouter(dependencies=[Depends(RequireRole(["MEMBER", "MANAGER", "ADMIN"]))])

@router.get("/bottlenecks", response_model=List[BottleneckStat])
def get_bottlenecks(db: Session = Depends(get_db)):
    cached = cache.get_cached_bottlenecks()
    if cached:
        return cached
    stats = analytics.compute_bottleneck_stats(db)
    cache.set_cached_bottlenecks([s.model_dump() if hasattr(s, "model_dump") else s for s in stats]) # Cache serialized dicts
    return stats

@router.get("/resolution-times", response_model=List[ResolutionTimeStat])
def get_resolution_times(db: Session = Depends(get_db)):
    cached = cache.get_cached_resolution_times()
    if cached:
        return cached
    stats = analytics.compute_resolution_time_distribution(db)
    cache.set_cached_resolution_times([s.model_dump() if hasattr(s, "model_dump") else s for s in stats])
    return stats
