from sqlalchemy.orm import Session
from uuid import UUID
from app.models.issues import Issue
from app.models.issue_events import IssueEvent
from app.schemas.issues import IssueCreate

def get_issue(db: Session, issue_id: UUID):
    return db.query(Issue).filter(Issue.id == issue_id).first()

def get_issues(db: Session, skip: int = 0, limit: int = 100):
    return db.query(Issue).offset(skip).limit(limit).all()

def create_issue(db: Session, issue: IssueCreate):
    db_issue = Issue(
        external_issue_id=issue.external_issue_id,
        project_id=issue.project_id,
        title=issue.title,
        description=issue.description,
        priority=issue.priority,
        issue_type=issue.issue_type,
        current_status=issue.current_status,
        assignee=issue.assignee
    )
    db.add(db_issue)
    db.commit()
    db.refresh(db_issue)
    return db_issue

def get_issue_events(db: Session, issue_id: UUID):
    return db.query(IssueEvent).filter(IssueEvent.issue_id == issue_id).order_by(IssueEvent.timestamp.asc()).all()
