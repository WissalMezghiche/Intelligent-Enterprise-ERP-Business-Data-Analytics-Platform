# Model Card — Supplier Delivery Risk

- **Objective:** Estimate the probability that a purchase order item is delivered after the promised date.
- **Target:** `late_flag = 1` when `on_time_flag = 0`.
- **Features:** historical on-time rate, historical lead time, order value, quantity, supplier lead time, defect history, month, reliability, category, country, location.
- **Leakage control:** features are limited to information available at or before order execution; evaluation uses a temporal split.
- **Models:** logistic regression baseline and random forest classifier.
- **Metrics:** precision, recall, F1, ROC-AUC, PR-AUC, confusion matrix.
- **Limitations:** synthetic labels and relationships; not a production credit or supplier-blocking model.
- **Actual metrics:** recorded in `reports/model_metrics.json` after training.
