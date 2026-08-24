import pandas as pd
import numpy as np
import os
import joblib
import sqlite3
import json
from datetime import datetime
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression, LinearRegression
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, average_precision_score, confusion_matrix,
    mean_absolute_error, mean_squared_error, r2_score
)

def evaluate_classification(y_true, y_pred, y_prob, name="Model"):
    print(f"\n--- {name} Classification Evaluation ---")
    acc = accuracy_score(y_true, y_pred)
    prec = precision_score(y_true, y_pred, zero_division=0)
    rec = recall_score(y_true, y_pred, zero_division=0)
    f1 = f1_score(y_true, y_pred, zero_division=0)
    
    print(f"Accuracy:  {acc:.4f}")
    print(f"Precision: {prec:.4f}")
    print(f"Recall:    {rec:.4f}")
    print(f"F1 Score:  {f1:.4f}")
    
    roc_auc = None
    pr_auc = None
    if y_prob is not None:
        roc_auc = roc_auc_score(y_true, y_prob)
        pr_auc = average_precision_score(y_true, y_prob)
        print(f"ROC-AUC:   {roc_auc:.4f}")
        print(f"PR-AUC:    {pr_auc:.4f}")
        
    print("Confusion Matrix:")
    print(confusion_matrix(y_true, y_pred))
    
    metrics = {
        "Accuracy": acc,
        "Precision": prec,
        "Recall": rec,
        "F1": f1,
        "ROC-AUC": roc_auc,
        "PR-AUC": pr_auc
    }
    return {k: round(v, 4) for k, v in metrics.items() if v is not None}

def evaluate_regression(y_true, y_pred, name="Model"):
    print(f"\n--- {name} Regression Evaluation ---")
    mae = mean_absolute_error(y_true, y_pred)
    rmse = np.sqrt(mean_squared_error(y_true, y_pred))
    r2 = r2_score(y_true, y_pred)
    
    print(f"MAE:  {mae:.4f}")
    print(f"RMSE: {rmse:.4f}")
    print(f"R²:   {r2:.4f}")
    
    metrics = {
        "MAE": mae,
        "RMSE": rmse,
        "R2": r2
    }
    return {k: round(v, 4) for k, v in metrics.items()}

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
    dataset_version = "v1-baseline"
    metrics_json = json.dumps(metrics)
    
    cursor.execute("""
        INSERT INTO model_versions (model_name, version, training_date, dataset_version, metrics)
        VALUES (?, ?, ?, ?, ?)
    """, (model_name, version, training_date, dataset_version, metrics_json))
    
    conn.commit()
    conn.close()
    print(f"Logged {model_name} {version} to database.")

def main():
    print("Loading Phase 3 features...")
    df = pd.read_csv(os.path.join("ml", "data", "features.csv"), parse_dates=['timestamp'])
    
    # We will sample the dataset to speed up training for the baseline
    # But chronological split requires contiguous blocks grouped by issue
    if len(df) > 200000:
        print("Downsampling to latest 200,000 snapshots for faster baseline training while keeping issues grouped...")
        # Get the latest timestamps
        latest_time = df['timestamp'].max()
        # To avoid splitting an issue in half by just picking tail(), we compute issue_first_seen
        # and sort by that, then pick the latest issues.
        
    print("Computing issue first seen timestamp to group snapshots...")
    df['issue_first_seen'] = df.groupby('key')['timestamp'].transform('min')
    
    # Sort by issue_first_seen, then by key, then by timestamp
    df = df.sort_values(by=['issue_first_seen', 'key', 'timestamp'])
    
    if len(df) > 200000:
        # Keep the most recent issues that sum up to roughly 200k snapshots
        # Find the row index that gives us the last 200k snapshots
        start_idx = len(df) - 200000
        # To avoid splitting an issue, find the key at start_idx
        boundary_key = df.iloc[start_idx]['key']
        # Find all snapshots for issues created on or after the first_seen time of boundary_key
        boundary_time = df.iloc[start_idx]['issue_first_seen']
        df = df[df['issue_first_seen'] >= boundary_time]
        print(f"Filtered to {len(df)} snapshots for training.")

    # Get unique keys in chronological order of their creation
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
    test_df = df[df['split'] == 'test']
    
    print(f"Chronological Split (Issues): Train={len(train_keys)}, Val={len(val_keys)}, Test={len(test_keys)}")
    print(f"Chronological Split (Snapshots): Train={len(train_df)}, Val={len(val_df)}, Test={len(test_df)}")
    
    # Save the split cutoffs for docs
    train_start = train_df['issue_first_seen'].min()
    train_end = train_df['issue_first_seen'].max()
    val_start = val_df['issue_first_seen'].min()
    val_end = val_df['issue_first_seen'].max()
    test_start = test_df['issue_first_seen'].min()
    test_end = test_df['issue_first_seen'].max()
    print(f"Train date range: {train_start} to {train_end}")
    print(f"Val date range: {val_start} to {val_end}")
    print(f"Test date range: {test_start} to {test_end}")
    
    # Define features
    num_features = ['status_change_count', 'comment_count', 'reassignment_count', 'time_elapsed_days']
    cat_features = ['current_status', 'current_priority']
    
    X_train, y_class_train, y_reg_train = train_df[num_features + cat_features], train_df['is_delayed'], train_df['remaining_resolution_time_days']
    X_val, y_class_val, y_reg_val = val_df[num_features + cat_features], val_df['is_delayed'], val_df['remaining_resolution_time_days']
    X_test, y_class_test, y_reg_test = test_df[num_features + cat_features], test_df['is_delayed'], test_df['remaining_resolution_time_days']
    
    # Preprocessing Pipeline
    preprocessor = ColumnTransformer(
        transformers=[
            ('num', StandardScaler(), num_features),
            ('cat', OneHotEncoder(handle_unknown='ignore', sparse_output=False), cat_features)
        ])
    
    os.makedirs(os.path.join("ml", "models"), exist_ok=True)
    
    # ==========================
    # CLASSIFICATION MODELS
    # ==========================
    print("\n--- Training Classification Baseline: Logistic Regression ---")
    clf_lr = Pipeline(steps=[('preprocessor', preprocessor),
                                   ('classifier', LogisticRegression(max_iter=1000, class_weight='balanced'))])
    clf_lr.fit(X_train, y_class_train)
    y_pred_val_lr = clf_lr.predict(X_val)
    y_prob_val_lr = clf_lr.predict_proba(X_val)[:, 1]
    metrics_lr = evaluate_classification(y_class_val, y_pred_val_lr, y_prob_val_lr, name="Logistic Regression (Val)")
    joblib.dump(clf_lr, os.path.join("ml", "models", "logistic_regression.joblib"))
    log_model_to_db("Logistic Regression", "v1.0", metrics_lr)
    
    print("\n--- Training Classification Baseline: Random Forest Classifier ---")
    # Reduced n_estimators and max_depth for fast baseline execution
    clf_rf = Pipeline(steps=[('preprocessor', preprocessor),
                              ('classifier', RandomForestClassifier(n_estimators=50, max_depth=10, random_state=42, n_jobs=-1, class_weight='balanced'))])
    clf_rf.fit(X_train, y_class_train)
    y_pred_val_rfc = clf_rf.predict(X_val)
    y_prob_val_rfc = clf_rf.predict_proba(X_val)[:, 1]
    metrics_rfc = evaluate_classification(y_class_val, y_pred_val_rfc, y_prob_val_rfc, name="Random Forest Classifier (Val)")
    joblib.dump(clf_rf, os.path.join("ml", "models", "random_forest_classifier.joblib"))
    log_model_to_db("Random Forest Classifier", "v1.0", metrics_rfc)
    
    # ==========================
    # REGRESSION MODELS
    # ==========================
    print("\n--- Training Regression Baseline: Linear Regression ---")
    reg_lr = Pipeline(steps=[('preprocessor', preprocessor),
                                   ('regressor', LinearRegression())])
    reg_lr.fit(X_train, y_reg_train)
    y_pred_val_lrr = reg_lr.predict(X_val)
    metrics_lrr = evaluate_regression(y_reg_val, y_pred_val_lrr, name="Linear Regression (Val)")
    joblib.dump(reg_lr, os.path.join("ml", "models", "linear_regression.joblib"))
    log_model_to_db("Linear Regression", "v1.0", metrics_lrr)
    
    print("\n--- Training Regression Baseline: Random Forest Regressor ---")
    reg_rf = Pipeline(steps=[('preprocessor', preprocessor),
                              ('regressor', RandomForestRegressor(n_estimators=50, max_depth=10, random_state=42, n_jobs=-1))])
    reg_rf.fit(X_train, y_reg_train)
    y_pred_val_rfr = reg_rf.predict(X_val)
    metrics_rfr = evaluate_regression(y_reg_val, y_pred_val_rfr, name="Random Forest Regressor (Val)")
    joblib.dump(reg_rf, os.path.join("ml", "models", "random_forest_regressor.joblib"))
    log_model_to_db("Random Forest Regressor", "v1.0", metrics_rfr)
    
    print("\nModels saved to ml/models/ and logged to database.")

if __name__ == "__main__":
    main()
