import pandas as pd
import numpy as np
from datetime import datetime
from sqlalchemy.orm import Session
from uuid import UUID
from app.repositories.issue_repository import get_issue, get_issue_events

def compute_issue_features(db: Session, issue_id: UUID) -> dict:
    """
    Re-implements the feature computation from scripts/generate_features.py
    for a single issue at the current time (T_now).
    """
    issue = get_issue(db, issue_id)
    if not issue:
        return None
    
    events = get_issue_events(db, issue_id)
    
    # Base static features
    features = {
        'key': issue.external_issue_id,
        'issue_type': issue.issue_type or 'UNKNOWN',
        'project': str(issue.project_id), # Ideally project.key, but using id for now
        'current_status': issue.current_status or 'UNKNOWN',
        'current_priority': issue.priority or 'UNKNOWN'
    }
    
    now = datetime.utcnow()
    features['time_elapsed_days'] = (now - issue.created_at).total_seconds() / 86400.0 if issue.created_at else 0.0
    
    if not events:
        features.update({
            'status_change_count': 0,
            'comment_count': 0,
            'reassignment_count': 0,
            'time_since_last_activity_days': features['time_elapsed_days']
        })
        return features

    # Process events
    df_events = pd.DataFrame([{
        'event_type': e.event_type,
        'timestamp': e.timestamp,
        'new_value': e.new_value
    } for e in events])
    
    features['status_change_count'] = int((df_events['event_type'] == 'STATUS_CHANGED').sum())
    features['comment_count'] = int((df_events['event_type'] == 'COMMENT_ADDED').sum())
    features['reassignment_count'] = int((df_events['event_type'] == 'REASSIGNED').sum())
    
    last_activity_time = df_events['timestamp'].max()
    features['time_since_last_activity_days'] = (now - last_activity_time).total_seconds() / 86400.0
    
    # Current status/priority from last event if any
    status_events = df_events[df_events['event_type'] == 'STATUS_CHANGED']
    if not status_events.empty:
        features['current_status'] = status_events.iloc[-1]['new_value'] or features['current_status']
        
    priority_events = df_events[df_events['event_type'] == 'PRIORITY_CHANGED']
    if not priority_events.empty:
        features['current_priority'] = priority_events.iloc[-1]['new_value'] or features['current_priority']

    return features
