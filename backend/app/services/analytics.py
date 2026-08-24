import pandas as pd
from sqlalchemy.orm import Session
from app.repositories.analytics_repository import get_all_status_transitions, get_issue_resolution_times, get_dashboard_metrics

def compute_bottleneck_stats(db: Session):
    transitions = get_all_status_transitions(db)
    if not transitions:
        return []
    
    # Create DataFrame: issue_id, previous_value, new_value, timestamp
    df = pd.DataFrame([{
        'issue_id': t.issue_id,
        'from_status': t.previous_value or 'UNKNOWN',
        'to_status': t.new_value,
        'timestamp': t.timestamp
    } for t in transitions])
    
    df = df.sort_values(by=['issue_id', 'timestamp'])
    
    # Calculate duration between transitions for the same issue
    df['duration'] = df.groupby('issue_id')['timestamp'].diff().dt.total_seconds() / 3600.0 # in hours
    
    # Shift to_status to pair with duration. 
    # The duration is how long it spent in 'from_status' before transitioning to 'to_status'
    # Actually, the diff gives the time between the PREVIOUS event and THIS event.
    # So the time spent in `previous_value` is `duration`.
    
    df = df.dropna(subset=['duration'])
    
    stats = []
    grouped = df.groupby(['from_status', 'to_status'])
    for (from_status, to_status), group in grouped:
        durations = group['duration']
        avg = durations.mean()
        delay_rate = (durations > 48.0).mean() # Mock threshold for delay
        stats.append({
            "from_status": from_status,
            "to_status": to_status,
            "average_hours": float(avg),
            "median_hours": float(durations.median()),
            "p75_hours": float(durations.quantile(0.75)),
            "p90_hours": float(durations.quantile(0.90)),
            "p95_hours": float(durations.quantile(0.95)),
            "transition_count": len(group),
            "delay_rate": float(delay_rate),
            "risk_level": "HIGH" if delay_rate > 0.3 else "MEDIUM" if delay_rate > 0.1 else "LOW"
        })
    return stats

def compute_resolution_time_distribution(db: Session):
    resolutions = get_issue_resolution_times(db)
    if not resolutions:
        return []
        
    df = pd.DataFrame([{
        'duration_days': (r.resolved_at - r.created_at).total_seconds() / 86400.0
    } for r in resolutions])
    
    stats = df['duration_days'].describe(percentiles=[0.5, 0.75, 0.9, 0.95])
    return [
        {"category": "median", "value": float(stats['50%'])},
        {"category": "p75", "value": float(stats['75%'])},
        {"category": "p90", "value": float(stats['90%'])},
        {"category": "p95", "value": float(stats['95%'])},
    ]

def get_summary(db: Session):
    return get_dashboard_metrics(db)
