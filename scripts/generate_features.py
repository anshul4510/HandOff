import pandas as pd
import numpy as np
import os
import kagglehub

def generate_features():
    print("Loading events...")
    events_path = os.path.join("ml", "data", "events.csv")
    events = pd.read_csv(events_path, parse_dates=['timestamp'])
    
    print("Downloading/Locating original dataset via kagglehub...")
    dataset_path = kagglehub.dataset_download("tedlozzo/apaches-jira-issues")
    issues_path = os.path.join(dataset_path, "issues.csv")
    
    print("Loading issues for static fields...")
    issues = pd.read_csv(issues_path, usecols=['key', 'issuetype.name', 'project.key'], low_memory=False)
    issues = issues.rename(columns={'issuetype.name': 'issue_type', 'project.key': 'project'})
    
    print("Sorting events by key and timestamp...")
    events = events.sort_values(by=['key', 'timestamp'])
    
    # Calculate time since last activity
    events['time_since_last_activity_days'] = events.groupby('key')['timestamp'].diff().dt.total_seconds() / 86400.0
    events['time_since_last_activity_days'] = events['time_since_last_activity_days'].fillna(0.0)
    
    print("Computing cumulative event counts...")
    events['is_status_change'] = (events['event_type'] == 'STATUS_CHANGED').astype(int)
    events['is_comment'] = (events['event_type'] == 'COMMENT_ADDED').astype(int)
    events['is_reassignment'] = (events['event_type'] == 'REASSIGNED').astype(int)
    
    events['status_change_count'] = events.groupby('key')['is_status_change'].cumsum()
    events['comment_count'] = events.groupby('key')['is_comment'].cumsum()
    events['reassignment_count'] = events.groupby('key')['is_reassignment'].cumsum()
    
    print("Forward-filling state variables (status, priority)...")
    events['current_status'] = np.where(events['event_type'] == 'STATUS_CHANGED', events['new_value'], np.nan)
    events['current_status'] = events.groupby('key')['current_status'].ffill()
    
    events['current_priority'] = np.where(events['event_type'] == 'PRIORITY_CHANGED', events['new_value'], np.nan)
    events['current_priority'] = events.groupby('key')['current_priority'].ffill()
    
    print("Getting issue creation and resolution times...")
    created_times = events[events['event_type'] == 'ISSUE_CREATED'].groupby('key')['timestamp'].min().reset_index()
    created_times = created_times.rename(columns={'timestamp': 'created_at'})
    
    resolved_times = events[events['event_type'] == 'RESOLVED'].groupby('key')['timestamp'].max().reset_index()
    resolved_times = resolved_times.rename(columns={'timestamp': 'resolved_at'})
    
    print("Merging creation/resolution times back to events...")
    events = events.merge(created_times, on='key', how='left')
    events = events.merge(resolved_times, on='key', how='left')
    
    # Drop unresolved issues for targets
    initial_count = events['key'].nunique()
    events = events.dropna(subset=['resolved_at', 'created_at'])
    resolved_count = events['key'].nunique()
    print(f"Target Definition: Excluded {initial_count - resolved_count} unresolved issues. Only resolved issues are used for training targets.")
    
    # Drop events that happened after resolution (prevent future leakage into total time if we were to use max timestamp)
    events = events[events['timestamp'] <= events['resolved_at']]
    
    print("Computing elapsed and remaining times...")
    events['time_elapsed_days'] = (events['timestamp'] - events['created_at']).dt.total_seconds() / 86400.0
    events['total_resolution_time_days'] = (events['resolved_at'] - events['created_at']).dt.total_seconds() / 86400.0
    events['remaining_resolution_time_days'] = (events['resolved_at'] - events['timestamp']).dt.total_seconds() / 86400.0
    
    events = events[events['total_resolution_time_days'] > 0]
    
    print("Defining Delay Target...")
    issue_resolutions = events[['key', 'total_resolution_time_days']].drop_duplicates()
    
    # Summary stats
    stats = issue_resolutions['total_resolution_time_days'].describe(percentiles=[.5, .75, .90, .95])
    print("\nResolution Time Distribution (Days):")
    print(stats)
    
    p75 = stats['75%']
    print(f"\nDelay Threshold Chosen: {p75:.2f} days (75th percentile)")
    events['is_delayed'] = (events['total_resolution_time_days'] > p75).astype(int)
    
    print("Extracting snapshots (at ISSUE_CREATED and STATUS_CHANGED)...")
    snapshots = events[events['event_type'].isin(['ISSUE_CREATED', 'STATUS_CHANGED'])].copy()
    
    # Merge static issue fields
    snapshots = snapshots.merge(issues, on='key', how='left')
    
    features = [
        'key', 'timestamp', 'current_status', 'current_priority', 
        'status_change_count', 'comment_count', 'reassignment_count', 
        'time_elapsed_days', 'time_since_last_activity_days',
        'issue_type', 'project',
        'total_resolution_time_days', 'remaining_resolution_time_days', 'is_delayed'
    ]
    
    snapshots = snapshots[features].copy()
    
    # Handle NaNs in categorical features safely
    snapshots['current_status'] = snapshots['current_status'].fillna('UNKNOWN')
    snapshots['current_priority'] = snapshots['current_priority'].fillna('UNKNOWN')
    snapshots['issue_type'] = snapshots['issue_type'].fillna('UNKNOWN')
    snapshots['project'] = snapshots['project'].fillna('UNKNOWN')
    
    print("Splitting dataset chronologically...")
    snapshots = snapshots.sort_values(by='timestamp')
    n = len(snapshots)
    train_end = int(0.7 * n)
    val_end = int(0.85 * n)
    
    snapshots['split'] = 'test'
    snapshots.iloc[:train_end, snapshots.columns.get_loc('split')] = 'train'
    snapshots.iloc[train_end:val_end, snapshots.columns.get_loc('split')] = 'val'
    
    print(f"Split sizes: Train={train_end}, Val={val_end - train_end}, Test={n - val_end}")
    
    print("\n--- Leakage Self-Check ---")
    sample = snapshots.sample(1).iloc[0]
    sample_key = sample['key']
    sample_time = sample['timestamp']
    print(f"Sample Snapshot: {sample_key} at {sample_time}")
    print(f"Elapsed Time: {sample['time_elapsed_days']:.2f} days, Comments: {sample['comment_count']}")
    
    # Verify no events after this snapshot were used for the cumulative features
    prior_events = events[(events['key'] == sample_key) & (events['timestamp'] <= sample_time)]
    actual_comments = prior_events['is_comment'].sum()
    print(f"Verification - Comments prior to this timestamp: {actual_comments}")
    assert actual_comments == sample['comment_count'], "LEAKAGE DETECTED! Future comments included."
    print("Leakage check PASSED for this sample.")
    
    threshold_path = os.path.join("ml", "data", "delay_threshold.txt")
    with open(threshold_path, "w") as f:
        f.write(str(p75))
    
    output_path = os.path.join("ml", "data", "features.csv")
    print(f"\nSaving {len(snapshots)} labeled snapshots to {output_path}...")
    snapshots.to_csv(output_path, index=False)
    print("Done!")

if __name__ == "__main__":
    generate_features()
