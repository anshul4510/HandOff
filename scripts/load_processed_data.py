import os
import sys
import pandas as pd
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import uuid

# Add the backend to sys.path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), 'backend'))

from app.models import Base, Project, Issue, IssueEvent, ModelVersion, Prediction

DATABASE_URL = "postgresql://postgres:postgres@localhost:5432/handoff"
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'ml', 'data')

def load_data():
    engine = create_engine(DATABASE_URL)
    Session = sessionmaker(bind=engine)
    session = Session()

    print("Loading data into PostgreSQL...")

    # Load issues
    # Assuming issues are stored or can be extracted from features or events
    # For Phase 7, we provide a robust loader skeleton to map the datasets
    try:
        # We assume clean_issues.parquet or similar was produced in Phase 2
        # If not, you'd load from the raw data and adapt here.
        issues_path = os.path.join(DATA_DIR, "features.parquet")
        if os.path.exists(issues_path):
            df_features = pd.read_parquet(issues_path)
            # Create a mock project for now
            project_id = uuid.uuid4()
            project = Project(id=project_id, key="APACHE", name="Apache Default Project")
            session.add(project)
            session.commit()
            
            # Map issues from features
            unique_issues = df_features[['issue_id']].drop_duplicates()
            for idx, row in unique_issues.iterrows():
                issue = Issue(
                    external_issue_id=row['issue_id'],
                    project_id=project_id,
                    title=f"Issue {row['issue_id']}",
                    current_status="Open" # Placeholder
                )
                session.add(issue)
            session.commit()
            print("Loaded issues.")
    except Exception as e:
        print(f"Error loading issues: {e}")
        session.rollback()

    # Load events
    try:
        events_path = os.path.join(DATA_DIR, "events.parquet")
        if os.path.exists(events_path):
            df_events = pd.read_parquet(events_path)
            # Add logic here to bulk_insert events mapping to the IssueEvent model
            print(f"Found {len(df_events)} events. Ready to load.")
    except Exception as e:
        print(f"Error loading events: {e}")

    # Load model version
    model_version = ModelVersion(
        model_name="XGBoost Classifier",
        version="v1.0",
        dataset_version="phase2_clean",
        feature_version="phase3_features"
    )
    session.add(model_version)
    session.commit()
    print("Created model version.")

    print("Data loading script ready for full pipeline integration.")

if __name__ == "__main__":
    load_data()
