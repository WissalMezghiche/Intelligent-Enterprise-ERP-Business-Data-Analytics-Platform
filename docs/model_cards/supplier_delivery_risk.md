# Model Card — Supplier Delivery Risk

- **Objective:** Estimate the probability that a purchase order item is delivered after the promised date.
- **Target:** `late_flag = 1` when `on_time_flag = 0`.
- **Features:** historical on-time rate, historical lead time, order value, quantity, supplier lead time, defect history, month, reliability, category, country, location.
- **Leakage control:** features are limited to information available at or before order execution; evaluation uses a temporal split.
- **Models:** logistic regression baseline and random forest classifier.
- **Metrics:** precision, recall, F1, ROC-AUC, PR-AUC, confusion matrix.
- **Limitations:** synthetic labels and relationships; not a production credit or supplier-blocking model.
- **Saved small-profile evaluation** (`reports/model_metrics.json`):
  - Logistic regression: precision 0.632, recall 0.632, F1 0.632, ROC-AUC 0.635, PR-AUC 0.704. Confusion matrix `[[29, 25], [25, 43]]`. Train 365, test 122.
  - Random forest: precision 0.584, recall 0.662, F1 0.621, ROC-AUC 0.585, PR-AUC 0.669.
