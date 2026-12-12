# Model Card — Procurement Spend Forecast

- **Objective:** Forecast monthly procurement expenditure.
- **Models:** naive seasonal baseline and seasonal linear regression.
- **Validation:** chronological holdout. Future months are not shuffled into training.
- **Metrics:** MAE, RMSE, WAPE.
- **Limitations:** short synthetic history; not a statutory financial forecast.
- **Saved small-profile evaluation** (`reports/model_metrics.json`), 23 training months and 8 holdout months:
  - Naive seasonal: MAE 13,703.80, RMSE 17,707.58, WAPE 0.662.
  - Seasonal regression: MAE 10,568.66, RMSE 13,318.61, WAPE 0.511.
