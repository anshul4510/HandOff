import pandas as pd
import numpy as np
import os
import joblib
import shap
import json
import sqlite3
from datetime import datetime
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, average_precision_score, confusion_matrix,
    mean_absolute_error, mean_squared_error, r2_score
)

def log_model_to_db(model_name, version, metrics):
    db_path = os.path.join("backend", "app", "handoff.db")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    training_date = datetime.utcnow().isoformat() + "Z"
    dataset_version = "v1-xgboost"
    metrics_json = json.dumps(metrics)
    cursor.execute("""
        INSERT INTO model_versions (model_name, version, training_date, dataset_version, metrics)
        VALUES (?, ?, ?, ?, ?)
    """, (model_name, version, training_date, dataset_version, metrics_json))
    conn.commit()
    conn.close()

def evaluate_class(y_true, y_pred, y_prob):
    return {
        "Accuracy": accuracy_score(y_true, y_pred),
        "Precision": precision_score(y_true, y_pred, zero_division=0),
        "Recall": recall_score(y_true, y_pred, zero_division=0),
        "F1 Score": f1_score(y_true, y_pred, zero_division=0),
        "ROC-AUC": roc_auc_score(y_true, y_prob),
        "PR-AUC": average_precision_score(y_true, y_prob)
    }

def evaluate_reg(y_true, y_pred):
    return {
        "MAE": mean_absolute_error(y_true, y_pred),
        "RMSE": np.sqrt(mean_squared_error(y_true, y_pred)),
        "R2": r2_score(y_true, y_pred)
    }

def main():
    print("Loading data for evaluation...")
    df = pd.read_csv(os.path.join("ml", "data", "features.csv"), parse_dates=['timestamp'])
    df['issue_first_seen'] = df.groupby('key')['timestamp'].transform('min')
    df = df.sort_values(by=['issue_first_seen', 'key', 'timestamp'])
    
    if len(df) > 200000:
        start_idx = len(df) - 200000
        boundary_time = df.iloc[start_idx]['issue_first_seen']
        df = df[df['issue_first_seen'] >= boundary_time]

    unique_keys = df[['key', 'issue_first_seen']].drop_duplicates().sort_values(by='issue_first_seen')['key'].tolist()
    n_keys = len(unique_keys)
    train_end_idx = int(0.7 * n_keys)
    val_end_idx = int(0.85 * n_keys)
    
    val_keys = set(unique_keys[train_end_idx:val_end_idx])
    test_keys = set(unique_keys[val_end_idx:])
    
    val_df = df[df['key'].isin(val_keys)]
    test_df = df[df['key'].isin(test_keys)]
    
    num_features = ['status_change_count', 'comment_count', 'reassignment_count', 'time_elapsed_days']
    cat_features = ['current_status', 'current_priority']
    
    X_val, y_class_val, y_reg_val = val_df[num_features + cat_features], val_df['is_delayed'], val_df['remaining_resolution_time_days']
    X_test, y_class_test, y_reg_test = test_df[num_features + cat_features], test_df['is_delayed'], test_df['remaining_resolution_time_days']
    
    print("Loading models...")
    models_dir = os.path.join("ml", "models")
    lr = joblib.load(os.path.join(models_dir, "logistic_regression.joblib"))
    rfc = joblib.load(os.path.join(models_dir, "random_forest_classifier.joblib"))
    xgbc = joblib.load(os.path.join(models_dir, "xgboost_classifier.joblib"))
    
    linreg = joblib.load(os.path.join(models_dir, "linear_regression.joblib"))
    rfr = joblib.load(os.path.join(models_dir, "random_forest_regressor.joblib"))
    xgbr = joblib.load(os.path.join(models_dir, "xgboost_regressor.joblib"))
    
    # ------------------
    # VALIDATION METRICS
    # ------------------
    print("\n--- CLASSIFICATION: VALIDATION COMPARISON ---")
    c_results = {}
    for name, m in [("Logistic Regression", lr), ("Random Forest", rfc), ("XGBoost", xgbc)]:
        y_pred = m.predict(X_val)
        y_prob = m.predict_proba(X_val)[:, 1]
        c_results[name] = evaluate_class(y_class_val, y_pred, y_prob)
    
    c_df = pd.DataFrame(c_results).T
    print(c_df.round(4))
    
    print("\n--- REGRESSION: VALIDATION COMPARISON ---")
    r_results = {}
    for name, m in [("Linear Regression", linreg), ("Random Forest Reg", rfr), ("XGBoost Reg", xgbr)]:
        y_pred = m.predict(X_val)
        r_results[name] = evaluate_reg(y_reg_val, y_pred)
        
    r_df = pd.DataFrame(r_results).T
    print(r_df.round(4))
    
    # ------------------
    # FINAL TEST METRICS
    # ------------------
    print("\n--- FINAL TEST METRICS (XGBoost) ---")
    y_test_pred_xgb = xgbc.predict(X_test)
    y_test_prob_xgb = xgbc.predict_proba(X_test)[:, 1]
    final_class_metrics = evaluate_class(y_class_test, y_test_pred_xgb, y_test_prob_xgb)
    print("Classification:")
    for k, v in final_class_metrics.items():
        print(f"  {k}: {v:.4f}")
    
    y_test_pred_xgbr = xgbr.predict(X_test)
    final_reg_metrics = evaluate_reg(y_reg_test, y_test_pred_xgbr)
    print("Regression:")
    for k, v in final_reg_metrics.items():
        print(f"  {k}: {v:.4f}")
        
    log_model_to_db("XGBoost Classifier", "v1.0", final_class_metrics)
    log_model_to_db("XGBoost Regressor", "v1.0", final_reg_metrics)
    
    # ------------------
    # EXPLAINABILITY
    # ------------------
    print("\n--- COMPUTING SHAP EXPLAINABILITY ---")
    # We explain the XGBClassifier.
    # The pipeline is: preprocessor -> classifier
    prep = xgbc.named_steps['preprocessor']
    model = xgbc.named_steps['classifier']
    
    X_test_proc = prep.transform(X_test)
    
    # Explainer
    explainer = shap.TreeExplainer(model)
    
    # We take a small sample to compute SHAP values for speed
    X_sample = X_test_proc[:500]
    shap_values = explainer.shap_values(X_sample)
    
    # Map feature names
    cat_feature_names = prep.named_transformers_['cat'].get_feature_names_out(cat_features)
    feature_names = num_features + list(cat_feature_names)
    
    global_importance = np.abs(shap_values).mean(axis=0)
    top_indices = np.argsort(global_importance)[::-1][:10]
    
    feature_labels = {
        'status_change_count': 'Prior Status Changes',
        'comment_count': 'Total Comments',
        'reassignment_count': 'Handoff Count',
        'time_elapsed_days': 'Time Since Creation',
    }
    
    print("\nTop 10 Global Features:")
    for idx in top_indices:
        raw_name = feature_names[idx]
        human_name = feature_labels.get(raw_name, raw_name)
        print(f"  {human_name} (Raw: {raw_name}): {global_importance[idx]:.4f}")
        
    print("\nEvaluation complete!")

if __name__ == "__main__":
    main()
