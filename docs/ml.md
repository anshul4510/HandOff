# Machine Learning Documentation

This document describes the targets, splits, and models used for the ML component of Handoff, including both Phase 4 baselines and Phase 5 XGBoost models.

## Target Definition

After analyzing the `tedlozzo/apaches-jira-issues` dataset, we observed the following resolution time distribution for resolved issues:
- **Median (p50)**: 11.84 days
- **75th Percentile (p75)**: 110.65 days
- **90th Percentile (p90)**: 617.80 days
- **95th Percentile (p95)**: 1185.26 days

**Classification Target (`is_delayed`)**: We define `is_delayed = 1` if the issue's total resolution time exceeds **110.65 days** (the 75th percentile). This threshold was chosen as it represents a significant delay relative to the typical median behavior, successfully capturing the long tail of severely delayed issues.

**Regression Target (`remaining_resolution_time_days`)**: Calculated as the total resolution time minus the time elapsed at the specific snapshot (`T`).

## Data Splitting Strategy

To avoid temporal leakage, we employ a **chronological split**. All snapshots belonging to a single issue are kept in the same split by grouping the snapshots based on the issue's `created_at` proxy (`issue_first_seen`).

### Split Results
For training the baselines, we downsampled to the most recent 200,000 snapshots, ensuring issues were not truncated:
- **Train (70%)**: 
  - Date Range: 2021-09-22 to 2023-09-14
  - Issues: 74,984
  - Snapshots: 154,378
- **Validation (15%)**:
  - Date Range: 2023-09-14 to 2024-03-30
  - Issues: 16,068
  - Snapshots: 23,014
- **Test (15%)**:
  - Date Range: 2024-03-30 to 2024-11-06
  - Issues: 16,068
  - Snapshots: 22,608

## Model Evaluation: Baselines vs. XGBoost

We performed lightweight hyperparameter tuning using early stopping on the validation set for the XGBoost models. To handle class imbalance in the classification task, `scale_pos_weight` was automatically computed on the training set (~7.32) to prioritize the minority "delayed" class.

### Classification Metrics (Validation Set Comparison)

| Model                      | Accuracy | Precision | Recall | F1 Score | ROC-AUC | PR-AUC |
|----------------------------|----------|-----------|--------|----------|---------|--------|
| Logistic Regression        | 0.3587   | 0.1257    | 0.9657 | 0.2224   | 0.6983  | 0.2894 |
| Random Forest              | 0.3650   | 0.1257    | 0.9552 | 0.2222   | 0.6967  | 0.2832 |
| **XGBoost Classifier**     | 0.3630   | 0.1259    | 0.9602 | 0.2226   | 0.6988  | 0.2873 |

*Conclusion*: XGBoost achieves a comparable (marginally superior) F1 score (0.2226) and ROC-AUC (0.6988) compared to Logistic Regression. The heavy prioritization of the minority class suppresses overall accuracy but achieves the desired extreme Recall rate (>96%) required for SLA-breach alerting.

### Regression Metrics (Validation Set Comparison)

| Model                      | MAE     | RMSE    | R²      |
|----------------------------|---------|---------|---------|
| Linear Regression          | 45.8714 | 69.0543 | -0.0266 |
| Random Forest Regressor    | 45.8672 | 69.0473 | -0.0264 |
| **XGBoost Regressor**      | 43.3185 | 67.3477 |  0.0235 |

*Conclusion*: XGBoost demonstrates a measurable improvement, reducing the Mean Absolute Error (MAE) by ~2.5 days and achieving a positive R² score on the validation set, breaking the performance barrier where linear and RF baselines struggled against the heavy-tailed label distribution.

### Final Test Set Evaluation
Evaluated exactly once on the hold-out test set using the winning XGBoost models:

**Classification**:
- Accuracy: 0.3194
- Precision: 0.0854
- Recall: 0.9389
- F1 Score: 0.1566
- ROC-AUC: 0.6861
- PR-AUC: 0.2881

**Regression**:
- MAE: 36.1741 days
- RMSE: 44.6244 days
- R²: -0.1399

## Explainability Layer

To satisfy the requirement of surfacing *why* an issue is delayed, we utilized `shap` (SHAP Values) calculated against the XGBoost Classifier model.

### Top Contributing Factors (Global Feature Importance)

The following list shows the top overall features driving the model's delay risk predictions, mapped to their human-readable frontend labels:

1. **Time Since Creation** (`time_elapsed_days`): 0.7487
2. **Prior Status Changes** (`status_change_count`): 0.7220
3. **Status: Resolved** (`current_status_Resolved`): 0.3303
4. **Status: Closed** (`current_status_Closed`): 0.1207
5. **Total Comments** (`comment_count`): 0.0751
6. **Handoff Count** (`reassignment_count`): 0.0592

*Insight*: SHAP cleanly identified that snapshots occurring at the "Resolved" or "Closed" statuses strongly dictate the prediction. While technically valid chronologically, this highlights a potential real-world product refinement: suppressing delay predictions entirely for issues that are currently resolved.
