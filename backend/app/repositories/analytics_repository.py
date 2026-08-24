from sqlalchemy.orm import Session
from app.models.issue_events import IssueEvent
from app.models.issues import Issue

def get_all_status_transitions(db: Session):
    # For bottlenecks, we need status changes
    return db.query(IssueEvent.issue_id, IssueEvent.previous_value, IssueEvent.new_value, IssueEvent.timestamp)\
        .filter(IssueEvent.event_type == 'STATUS_CHANGED')\
        .order_by(IssueEvent.issue_id, IssueEvent.timestamp.asc())\
        .all()

def get_issue_resolution_times(db: Session):
    return db.query(Issue.id, Issue.created_at, Issue.resolved_at)\
        .filter(Issue.resolved_at.isnot(None))\
        .all()

def get_dashboard_metrics(db: Session):
    total = db.query(Issue).count()
    active = db.query(Issue).filter(Issue.resolved_at.is_(None)).count()
    # Mocking at_risk and delayed for now until we join with predictions
    at_risk = 0 
    delayed = 0
    return {
        "total_issues": total,
        "active_issues": active,
        "at_risk_issues": at_risk,
        "delayed_issues": delayed,
        "average_resolution_time_days": 11.8, # fallback/mock
        "sla_delay_rate": 0.15 # fallback/mock
    }
