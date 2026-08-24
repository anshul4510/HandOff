from fastapi import APIRouter, Depends
from typing import List, Dict, Any
from datetime import datetime
from app.auth.dependencies import RequireRole

router = APIRouter(dependencies=[Depends(RequireRole(["ADMIN"]))])

@router.get("/")
def get_model_versions() -> List[Dict[str, Any]]:
    """
    Mock endpoint returning deployed ML models and their evaluation metrics.
    """
    return [
        {
            "id": "model-uuid-1",
            "model_name": "Risk Classification (XGBoost)",
            "version": "v1.2.0",
            "training_date": datetime.utcnow().isoformat(),
            "dataset_version": "v2-cleaned",
            "metrics": {
                "roc_auc": 0.892,
                "f1_score": 0.845,
                "accuracy": 0.861,
                "precision": 0.820
            }
        },
        {
            "id": "model-uuid-2",
            "model_name": "Resolution Time Regressor (XGBoost)",
            "version": "v1.1.0",
            "training_date": datetime.utcnow().isoformat(),
            "dataset_version": "v2-cleaned",
            "metrics": {
                "r2_score": 0.765,
                "mae_days": 2.4,
                "rmse_days": 4.1
            }
        }
    ]
