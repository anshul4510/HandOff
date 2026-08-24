import pandas as pd
import numpy as np
import os
import joblib
from xgboost import XGBClassifier, XGBRegressor
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
import json
import sqlite3
from datetime import datetime

def log_model_to_db(model_name, version, metrics):
    os.makedirs(os.path.join("backend", "app"), exist_ok=True)
    db_path = os.path.join("backend", "app", "handoff.db")
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS model_versions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            model_name TEXT NOT NULL,
            version TEXT NOT NULL,
            training_date TEXT NOT NULL,
            dataset_version TEXT NOT NULL,
            metrics TEXT NOT NULL
        )
    """)
    
    training_date = datetime.utcnow().isoformat() + "Z"
    dataset_version = "v1-xgboost"
    metrics_json = json.dumps(metrics)
    
    cursor.execute("""
        INSERT INTO model_versions (model_name, version, training_date, dataset_version, metrics)
        VALUES (?, ?, ?, ?, ?)
    """, (model_name, version, training_date, dataset_version, metrics_json))
    
    conn.commit()
    conn.close()
    print(f"Logged {model_name} {version} to database.")

def main():
    print("Loading Phase 3 features for XGBoost...")
    df = pd.read_csv(os.path.join("ml", "data", "features.csv"), parse_dates=['timestamp'])
    
    print("Computing issue first seen timestamp to group snapshots...")
    df['issue_first_seen'] = df.groupby('key')['timestamp'].transform('min')
    df = df.sort_values(by=['issue_first_seen', 'key', 'timestamp'])
    
    if len(df) > 200000:
        print("Downsampling to latest 200,000 snapshots to align with baselines...")
        start_idx = len(df) - 200000
        boundary_time = df.iloc[start_idx]['issue_first_seen']
        df = df[df['issue_first_seen'] >= boundary_time]

    unique_keys = df[['key', 'issue_first_seen']].drop_duplicates().sort_values(by='issue_first_seen')['key'].tolist()
    n_keys = len(unique_keys)
    train_end_idx = int(0.7 * n_keys)
    val_end_idx = int(0.85 * n_keys)
    
    train_keys = set(unique_keys[:train_end_idx])
    val_keys = set(unique_keys[train_end_idx:val_end_idx])
    test_keys = set(unique_keys[val_end_idx:])
    
    df['split'] = 'test'
    df.loc[df['key'].isin(train_keys), 'split'] = 'train'
    df.loc[df['key'].isin(val_keys), 'split'] = 'val'
    
    train_df = df[df['split'] == 'train']
    val_df = df[df['split'] == 'val']
    
    num_features = ['status_change_count', 'comment_count', 'reassignment_count', 'time_elapsed_days']
    cat_features = ['current_status', 'current_priority']
    
    X_train, y_class_train, y_reg_train = train_df[num_features + cat_features], train_df['is_delayed'], train_df['remaining_resolution_time_days']
    X_val, y_class_val, y_reg_val = val_df[num_features + cat_features], val_df['is_delayed'], val_df['remaining_resolution_time_days']
    
    # Preprocessor
    preprocessor = ColumnTransformer(
        transformers=[
            ('num', StandardScaler(), num_features),
            ('cat', OneHotEncoder(handle_unknown='ignore', sparse_output=False), cat_features)
        ])
    
    X_train_proc = preprocessor.fit_transform(X_train)
    X_val_proc = preprocessor.transform(X_val)
    
    # Save the preprocessor
    os.makedirs(os.path.join("ml", "models"), exist_ok=True)
    joblib.dump(preprocessor, os.path.join("ml", "models", "preprocessor.joblib"))
    
    # ==========================
    # XGBoost Classification
    # ==========================
    print("\n--- Tuning & Training XGBoost Classifier ---")
    pos_weight = (len(y_class_train) - y_class_train.sum()) / y_class_train.sum()
    print(f"Computed scale_pos_weight for class imbalance: {pos_weight:.2f}")
    
    clf = XGBClassifier(
        n_estimators=1000, 
        learning_rate=0.05, 
        max_depth=6,
        subsample=0.8,
        scale_pos_weight=pos_weight,
        random_state=42, 
        n_jobs=-1,
        early_stopping_rounds=50
    )
    
    clf.fit(
        X_train_proc, y_class_train,
        eval_set=[(X_val_proc, y_class_val)],
        verbose=100
    )
    
    # Keep the final model + preprocessor as a pipeline for easier deployment
    full_clf_pipeline = Pipeline(steps=[
        ('preprocessor', preprocessor),
        ('classifier', clf)
    ])
    joblib.dump(full_clf_pipeline, os.path.join("ml", "models", "xgboost_classifier.joblib"))
    
    # ==========================
    # XGBoost Regression
    # ==========================
    print("\n--- Tuning & Training XGBoost Regressor ---")
    reg = XGBRegressor(
        n_estimators=1000,
        learning_rate=0.05,
        max_depth=6,
        subsample=0.8,
        random_state=42,
        n_jobs=-1,
        early_stopping_rounds=50
    )
    
    reg.fit(
        X_train_proc, y_reg_train,
        eval_set=[(X_val_proc, y_reg_val)],
        verbose=100
    )
    
    full_reg_pipeline = Pipeline(steps=[
        ('preprocessor', preprocessor),
        ('regressor', reg)
    ])
    joblib.dump(full_reg_pipeline, os.path.join("ml", "models", "xgboost_regressor.joblib"))
    
    print("XGBoost models saved successfully.")

if __name__ == "__main__":
    main()
