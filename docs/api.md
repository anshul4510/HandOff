# Handoff API Documentation

This document describes the Phase 8 REST endpoints exposed by the FastAPI backend.

## Issues

### `POST /api/issues`
**Role:** `MANAGER`, `ADMIN`
Creates a new issue record in the database.
- **Request Body**: `IssueCreate` (JSON)
- **Response**: `IssueResponse` (JSON)

### `GET /api/issues`
**Role:** `MEMBER`, `MANAGER`, `ADMIN`
Lists issues with pagination.
- **Query Params**: `skip` (int), `limit` (int)
- **Response**: Array of `IssueResponse`

### `GET /api/issues/{id}`
**Role:** `MEMBER`, `MANAGER`, `ADMIN`
Returns issue details alongside its entire event timeline.
- **Response**: `IssueDetailResponse`

---

## Intelligence & Predictions

### `GET /api/issues/{id}/risk`
**Role:** `MEMBER`, `MANAGER`, `ADMIN`
Recomputes the current state features for the issue, runs the Phase 5 XGBoost models, and returns the risk level and predicted resolution time. It also computes SHAP explainability factors and logs the prediction to the database.
- **Response**: `PredictionResponse`
```json
{
  "risk_score": 0.82,
  "risk_level": "HIGH",
  "predicted_resolution_time": 18.4,
  "contributing_factors": {
    "time_elapsed_days": 0.45,
    "status_change_count": 0.32
  },
  "model_version_id": "uuid",
  "created_at": "2026-08-24T12:00:00Z"
}
```

### `GET /api/issues/{id}/similar`
**Role:** `MEMBER`, `MANAGER`, `ADMIN`
Retrieves top-K similar historical issues based on semantic similarity of text embeddings (Phase 6).
- **Response**: Array of `SimilarIssueResponse`

---

## Workflows & Analytics

### `GET /api/workflows`
**Role:** `MEMBER`, `MANAGER`, `ADMIN`
Lists workflow stages.
- **Query Params**: `skip` (int), `limit` (int)
- **Response**: Array of `WorkflowStageResponse`

### `GET /api/workflows/{id}`
**Role:** `MEMBER`, `MANAGER`, `ADMIN`
Returns details for a specific workflow stage.
- **Response**: `WorkflowStageResponse`

### `GET /api/analytics/bottlenecks`
**Role:** `MEMBER`, `MANAGER`, `ADMIN`
Computes bottleneck statistics (average duration, delay rate) for each status transition based directly on the `issue_events` changelog.
- **Response**: Array of `BottleneckStat`

### `GET /api/analytics/resolution-times`
**Role:** `MEMBER`, `MANAGER`, `ADMIN`
Computes the resolution-time distribution statistics (median, p75, p90, p95).
- **Response**: Array of `ResolutionTimeStat`

### `GET /api/dashboard/summary`
**Role:** `MEMBER`, `MANAGER`, `ADMIN`
Returns aggregate counts for the frontend dashboard.
- **Response**: `DashboardSummary`
