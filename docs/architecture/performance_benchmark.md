# Performance Benchmark Report

**Date:** 2026-12-12  
**Machine:** Dell Latitude 5330, Intel Core i5-1245U, 15.69 GB RAM  
**Profile measured:** `small`  
**These figures are measured results, not targets.**

| Measure | Result |
|---|---|
| Synthetic generation | 1.55 seconds |
| Full pipeline including training | 11.63 seconds |
| Model training | 1.34 seconds |
| dbt run | 6.36 seconds |
| dbt tests | 0.67 seconds |
| Pytest suite | about 36 to 39 seconds |
| Process events generated | 4,291 |
| Purchase orders generated | 250 |
| Sales orders generated | 350 |
| Inventory movements | 1,550 |
| GL lines | 3,732 |

The standard profile is configured in `configs/profiles.yaml` and was not the profile used for this verified run. It should be executed separately when a longer local demonstration is required.

Analytical queries used DuckDB SQL. Dashboard pages loaded from the existing warehouse without retraining.
