# Model Card — Invoice Anomaly Detection

- **Objective:** Flag invoices that require analyst review.
- **Methods:** deterministic three-way matching rules plus Isolation Forest.
- **Rules:** duplicate invoice, price mismatch, quantity mismatch, missing goods receipt, unusual amount, currency mismatch.
- **Evaluation:** compared with separately stored synthetic anomaly labels.
- **Limitations:** alerts are decision-support indicators, not confirmed fraud.
- **Saved small-profile evaluation** (`reports/model_metrics.json`): 253 labeled invoices, 14 positive labels, precision 0.212, recall 1.000, F1 0.350.
