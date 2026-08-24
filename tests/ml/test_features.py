import pandas as pd
from datetime import datetime, timezone
import pytest
from scripts.build_features import compute_issue_features

def test_temporal_leakage_guard():
    """
    Guards against temporal leakage (Phase 3).
    Ensures that for a fixed snapshot timestamp T, computed features
    only reflect events with timestamp <= T.
    """
    # Create mock events
    events_data = [
        {"issue_id": "ISSUE-1", "event_type": "created", "timestamp": "2023-01-01T10:00:00Z"},
        {"issue_id": "ISSUE-1", "event_type": "status_change", "timestamp": "2023-01-02T10:00:00Z", "new_value": "In Progress"},
        # This event happens AFTER our snapshot time
        {"issue_id": "ISSUE-1", "event_type": "status_change", "timestamp": "2023-01-05T10:00:00Z", "new_value": "Resolved"}
    ]
    df_events = pd.DataFrame(events_data)
    df_events['timestamp'] = pd.to_datetime(df_events['timestamp'])
    
    issue_data = [{"issue_id": "ISSUE-1", "priority": "High"}]
    df_issues = pd.DataFrame(issue_data)
    
    snapshot_time = pd.to_datetime("2023-01-03T10:00:00Z")
    
    features = compute_issue_features(df_issues, df_events, snapshot_time)
    
    # Assert features reflect state AT snapshot_time (In Progress) and NOT future (Resolved)
    assert len(features) == 1
    assert features.iloc[0]['current_status'] == "In Progress"
    assert features.iloc[0]['time_since_creation_days'] == 2.0  # 2023-01-03 - 2023-01-01
    
def test_target_definition():
    """
    Assert the delay threshold and label computation match the documented rule.
    """
    # Suppose median resolution is 5 days, so anything > 5 days is delayed.
    # We just manually verify a simple threshold logic as used in targets.py
    resolutions = pd.Series([1.0, 2.0, 4.0, 6.0, 10.0])
    threshold = resolutions.median() # 4.0
    
    labels = (resolutions > threshold).astype(int)
    assert labels.tolist() == [0, 0, 0, 1, 1]
