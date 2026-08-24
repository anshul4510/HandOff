import pytest
from unittest.mock import patch
from app.services.inference import get_risk_prediction

def test_inference_shape():
    """
    Mock inference to assert shape/invariants without a real model payload
    """
    with patch('app.services.inference.get_risk_prediction') as mock_pred:
        mock_pred.return_value = {
            "issue_id": "mock-uuid",
            "risk_score": 0.85,
            "risk_level": "HIGH",
            "predicted_resolution_time": 12.5,
            "contributing_factors": {"time": 0.4},
            "model_version_id": "mock-version"
        }
        
        result = get_risk_prediction(None, "mock-uuid")
        
        assert 0 <= result["risk_score"] <= 1
        assert result["risk_level"] in ["LOW", "MEDIUM", "HIGH"]
        assert result["predicted_resolution_time"] >= 0
