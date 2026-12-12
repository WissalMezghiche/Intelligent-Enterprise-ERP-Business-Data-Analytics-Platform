# Model Card — Procurement Spend Forecast

- **Objective:** Forecast monthly procurement expenditure.
- **Models:** naive seasonal baseline and seasonal linear regression.
- **Validation:** chronological holdout. Future months are not shuffled into training.
- **Metrics:** MAE, RMSE, WAPE.
- **Limitations:** short synthetic history; not a statutory financial forecast.
- **Actual metrics:** recorded in `reports/model_metrics.json` after training.
