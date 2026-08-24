import os
import json
import logging
import kagglehub
import pandas as pd
from ml.preprocessing.schema_config import SCHEMA

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

import csv
import sys
# Increase CSV field size limit for giant text bodies
csv.field_size_limit(2147483647)

def load_csv_safe_chunks(file_path, cols, chunksize=100000):
    logger.info(f"Loading {file_path} using pandas chunking to avoid memory issues and speed up...")
    
    # Read the header first to only request usecols that actually exist in the file
    header = pd.read_csv(file_path, nrows=0, engine='python', on_bad_lines='skip').columns.tolist()
    valid_cols = [c for c in cols if c in header]
    
    for chunk in pd.read_csv(file_path, usecols=valid_cols, chunksize=chunksize, engine='python', on_bad_lines='skip'):
        yield chunk

def get_dataset_paths():
    logger.info("Locating dataset via kagglehub...")
    path = kagglehub.dataset_download("tedlozzo/apaches-jira-issues")
    return {
        'issues': os.path.join(path, "issues.csv"),
        'changelog': os.path.join(path, "changelog.csv"),
        'comments': os.path.join(path, "comments.csv")
    }

def process_issues(issues):
    cfg = SCHEMA['issues']
    events = []
    
    # ISSUE_CREATED
    if cfg['created_at'] in issues.columns:
        df_created = issues[[cfg['issue_id'], cfg['created_at']]].copy()
        df_created['event_type'] = 'ISSUE_CREATED'
        df_created['timestamp'] = pd.to_datetime(df_created[cfg['created_at']], utc=True, errors='coerce')
        df_created = df_created.dropna(subset=['timestamp'])
        df_created['previous_value'] = None
        df_created['new_value'] = None
        df_created['metadata'] = "{}"
        
        # Rename standard columns
        df_created = df_created.rename(columns={cfg['issue_id']: 'issue_id'})
        events.append(df_created[['issue_id', 'event_type', 'timestamp', 'previous_value', 'new_value', 'metadata']])
        logger.info(f"Generated {len(df_created)} ISSUE_CREATED events.")
        
    # RESOLVED
    if cfg['resolved_at'] in issues.columns:
        df_resolved = issues[[cfg['issue_id'], cfg['resolved_at']]].dropna(subset=[cfg['resolved_at']]).copy()
        df_resolved['event_type'] = 'RESOLVED'
        df_resolved['timestamp'] = pd.to_datetime(df_resolved[cfg['resolved_at']], utc=True, errors='coerce')
        
        initial_len = len(df_resolved)
        df_resolved = df_resolved.dropna(subset=['timestamp'])
        dropped = initial_len - len(df_resolved)
        if dropped > 0:
            logger.warning(f"Dropped {dropped} RESOLVED events due to unparseable timestamps.")
            
        df_resolved['previous_value'] = None
        df_resolved['new_value'] = None
        df_resolved['metadata'] = "{}"
        
        df_resolved = df_resolved.rename(columns={cfg['issue_id']: 'issue_id'})
        events.append(df_resolved[['issue_id', 'event_type', 'timestamp', 'previous_value', 'new_value', 'metadata']])
        logger.info(f"Generated {len(df_resolved)} RESOLVED events.")

    return events

def process_changelog(changelog):
    cfg = SCHEMA['changelog']
    
    # Drop duplicates
    initial_len = len(changelog)
    changelog = changelog.drop_duplicates()
    dropped_dups = initial_len - len(changelog)
    if dropped_dups > 0:
        logger.info(f"Dropped {dropped_dups} duplicate rows in changelog.")
    
    changelog['timestamp'] = pd.to_datetime(changelog[cfg['timestamp']], utc=True, errors='coerce')
    
    initial_len = len(changelog)
    changelog = changelog.dropna(subset=['timestamp', cfg['issue_id']])
    dropped_na = initial_len - len(changelog)
    if dropped_na > 0:
        logger.warning(f"Dropped {dropped_na} changelog events due to missing issue_id or unparseable timestamp.")
        
    # Vectorized event mapping
    field_lower = changelog[cfg['field_changed']].astype(str).str.lower()
    changelog['event_type'] = 'FIELD_CHANGED'
    changelog.loc[field_lower.str.contains('status', na=False), 'event_type'] = 'STATUS_CHANGED'
    changelog.loc[field_lower.str.contains('priority', na=False), 'event_type'] = 'PRIORITY_CHANGED'
    changelog.loc[field_lower.str.contains('assignee', na=False), 'event_type'] = 'REASSIGNED'
    
    # Vectorized metadata construction
    # Escape quotes in field names to keep JSON valid
    field_escaped = changelog[cfg['field_changed']].fillna('').astype(str).str.replace('"', '\\"')
    changelog['metadata'] = '{"field": "' + field_escaped + '"}'
    
    changelog = changelog.rename(columns={
        cfg['issue_id']: 'issue_id',
        cfg['from_value']: 'previous_value',
        cfg['to_value']: 'new_value'
    })
    
    res = changelog[['issue_id', 'event_type', 'timestamp', 'previous_value', 'new_value', 'metadata']]
    logger.info(f"Generated {len(res)} changelog events.")
    return [res]

def process_comments(comments):
    cfg = SCHEMA['comments']
    
    # Drop duplicates
    initial_len = len(comments)
    comments = comments.drop_duplicates()
    if initial_len - len(comments) > 0:
        logger.info(f"Dropped {initial_len - len(comments)} duplicate rows in comments.")
        
    comments['timestamp'] = pd.to_datetime(comments[cfg['timestamp']], utc=True, errors='coerce')
    
    initial_len = len(comments)
    comments = comments.dropna(subset=['timestamp', cfg['issue_id']])
    if initial_len - len(comments) > 0:
        logger.warning(f"Dropped {initial_len - len(comments)} comments due to missing issue_id or unparseable timestamp.")

    comments['event_type'] = 'COMMENT_ADDED'
    comments['previous_value'] = None
    comments['new_value'] = None
    
    # Vectorized metadata construction
    author_escaped = comments[cfg['author']].fillna('Unknown').astype(str).str.replace('"', '\\"')
    comment_len = comments[cfg['body']].fillna('').astype(str).str.len().astype(str)
    comments['metadata'] = '{"author": "' + author_escaped + '", "comment_length": ' + comment_len + '}'
    
    comments = comments.rename(columns={cfg['issue_id']: 'issue_id'})
    
    res = comments[['issue_id', 'event_type', 'timestamp', 'previous_value', 'new_value', 'metadata']]
    logger.info(f"Generated {len(res)} COMMENT_ADDED events.")
    return [res]

def process_links():
    cfg = SCHEMA['links']
    if cfg['timestamp'] is None:
        logger.info("Links table has no timestamp field in schema_config. Skipping LINK_ADDED events.")
    return []

def build_all_events():
    paths = get_dataset_paths()
    all_events_dfs = []
    
    # Process issues in chunks
    issues_cols = [v for k, v in SCHEMA['issues'].items() if v is not None]
    for chunk in load_csv_safe_chunks(paths['issues'], issues_cols):
        all_events_dfs.extend(process_issues(chunk))
        
    # Process changelog in chunks
    changelog_cols = [v for k, v in SCHEMA['changelog'].items() if v is not None]
    for chunk in load_csv_safe_chunks(paths['changelog'], changelog_cols):
        all_events_dfs.extend(process_changelog(chunk))
        
    # Process comments in chunks
    comments_cols = [v for k, v in SCHEMA['comments'].items() if v is not None]
    for chunk in load_csv_safe_chunks(paths['comments'], comments_cols):
        all_events_dfs.extend(process_comments(chunk))
        
    # Process links
    all_events_dfs.extend(process_links())
    
    logger.info("Concatenating all events...")
    final_df = pd.concat(all_events_dfs, ignore_index=True)
    
    logger.info("Sorting chronologically by issue_id and timestamp...")
    final_df = final_df.sort_values(by=['issue_id', 'timestamp']).reset_index(drop=True)
    
    return final_df

def main():
    events_df = build_all_events()
    
    out_dir = os.path.join("ml", "data", "processed")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "issue_events.parquet")
    
    logger.info(f"Saving {len(events_df)} total events to {out_path}...")
    try:
        events_df.to_parquet(out_path, index=False)
    except ImportError:
        logger.warning("pyarrow or fastparquet not found. Falling back to CSV.")
        out_path_csv = os.path.join(out_dir, "issue_events.csv")
        events_df.to_csv(out_path_csv, index=False)
    
    logger.info("Done!")
    
    print("\n" + "="*50)
    print("PHASE 2 SUMMARY")
    print("="*50)
    print(f"Total events: {len(events_df)}")
    total_issues = events_df['issue_id'].nunique()
    print(f"Total issues: {total_issues}")
    if total_issues > 0:
        print(f"Avg events per issue: {len(events_df) / total_issues:.2f}")
    
    sample_issue = events_df['issue_id'].dropna().iloc[0] if len(events_df) > 0 else None
    if sample_issue:
        print(f"\nSample Timeline for issue {sample_issue}:")
        sample_df = events_df[events_df['issue_id'] == sample_issue]
        for _, row in sample_df.iterrows():
            print(f"[{row['timestamp']}] {row['event_type']} "
                  f"(prev: {row['previous_value']} -> new: {row['new_value']}) "
                  f"| meta: {row['metadata']}")

if __name__ == "__main__":
    main()
