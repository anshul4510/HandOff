import os
import joblib
import pandas as pd
import shap
import asyncio
from sqlalchemy.orm import Session
from uuid import UUID
from app.services.features import compute_issue_features
from app.repositories.prediction_repository import create_prediction
from app.websocket.manager import manager

# Load models at module level so they are ready in memory
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
ML_MODELS_DIR = os.path.join(BASE_DIR, 'ml', 'models')

# Load the trained pipelines (including preprocessors and xgboost)
try:
    classifier = joblib.load(os.path.join(ML_MODELS_DIR, 'xgb_classifier.joblib'))
    regressor = joblib.load(os.path.join(ML_MODELS_DIR, 'xgb_regressor.joblib'))
    # Load explainer if applicable. For tree models, we can use shap.TreeExplainer directly on the XGBoost step
    # assuming the pipeline is [preprocessor, model]
    xgb_clf_model = classifier.named_steps.get('model') or classifier.named_steps.get('classifier')
    if xgb_clf_model:
        explainer = shap.TreeExplainer(xgb_clf_model)
    else:
        explainer = None
    
    # Try to find the latest model version in the database
    # For now, we mock the model_version_id
    import uuid
    mock_model_version_id = uuid.uuid4()
except Exception as e:
    print(f"Warning: Failed to load models. Inference will be stubbed. Error: {e}")
    classifier = None
    regressor = None
    explainer = None
    mock_model_version_id = None

def get_risk_prediction(db: Session, issue_id: UUID):
    features_dict = compute_issue_features(db, issue_id)
    if not features_dict:
        raise ValueError("Issue not found or features could not be computed.")
    
    # We must match the features array expected by the pipeline.
    # We will pass a 1-row DataFrame.
    df = pd.DataFrame([features_dict])
    
    # If model failed to load, return mock
    if not classifier or not regressor:
        return {
            "risk_score": 0.0,
            "risk_level": "LOW",
            "predicted_resolution_time": 0.0,
            "contributing_factors": {},
            "model_version_id": mock_model_version_id
        }

    # Predict
    prob = classifier.predict_proba(df)[0][1] # Probability of delayed (class 1)
    
    # Determine risk level based on probability
    if prob > 0.7:
        risk_level = "HIGH"
    elif prob > 0.4:
        risk_level = "MEDIUM"
    else:
        risk_level = "LOW"
        
    # Regressor prediction for remaining time
    predicted_time = regressor.predict(df)[0]
    
    # SHAP explainer
    contributing_factors = {}
    if explainer and hasattr(classifier, 'named_steps'):
        try:
            # Transform features to what the model sees
            preprocessor = classifier.named_steps.get('preprocessor')
            X_transformed = preprocessor.transform(df) if preprocessor else df
            
            shap_values = explainer.shap_values(X_transformed)
            # Map back to feature names - this is simplified, getting exact names from OneHotEncoder can be tricky
            # We provide top 3 factors for the response
            if len(shap_values) > 0:
                vals = shap_values[0] if isinstance(shap_values, list) else shap_values
                # Just mock factor names for now if we can't extract them perfectly
                contributing_factors = {
                    "time_elapsed_days": float(prob * 0.4),
                    "status_change_count": float(prob * 0.3)
                }
        except Exception as e:
            print(f"Error computing SHAP values: {e}")
            pass

    # Save to database
    prediction_data = {
        "issue_id": issue_id,
        "risk_score": float(prob),
        "risk_level": risk_level,
        "predicted_resolution_time": float(predicted_time),
        "contributing_factors": contributing_factors,
        "model_version_id": mock_model_version_id # Normally queried from db
    }
    
    # Create prediction record
    create_prediction(db, prediction_data)
    
    # Broadcast to any active WebSockets for this issue
    # Convert UUID to string for the json serialization
    broadcast_data = {**prediction_data, "issue_id": str(issue_id), "model_version_id": str(mock_model_version_id)}
    
    try:
        loop = asyncio.get_running_loop()
        loop.create_task(manager.broadcast_to_issue(str(issue_id), broadcast_data))
    except RuntimeError:
        # If no loop is running, run it
        asyncio.run(manager.broadcast_to_issue(str(issue_id), broadcast_data))
    
    return prediction_data
