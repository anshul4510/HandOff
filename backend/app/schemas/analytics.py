from pydantic import BaseModel
from typing import List

class BottleneckStat(BaseModel):
    from_status: str
    to_status: str
    average_hours: float
    median_hours: float
    p75_hours: float
    p90_hours: float
    p95_hours: float
    transition_count: int
    delay_rate: float
    risk_level: str

class ResolutionTimeStat(BaseModel):
    category: str
    value: float

class DashboardSummary(BaseModel):
    total_issues: int
    active_issues: int
    at_risk_issues: int
    delayed_issues: int
    average_resolution_time_days: float
    sla_delay_rate: float
