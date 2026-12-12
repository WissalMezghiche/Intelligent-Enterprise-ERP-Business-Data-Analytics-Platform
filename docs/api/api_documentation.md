# API Documentation

Base URL locally: `http://127.0.0.1:8000`

OpenAPI UI: `http://127.0.0.1:8000/docs`

## Endpoints

- `GET /health`
- `GET /api/v1/kpis`
- `GET /api/v1/procurement/summary`
- `GET /api/v1/procurement/orders`
- `GET /api/v1/suppliers`
- `GET /api/v1/suppliers/{supplier_id}`
- `GET /api/v1/suppliers/{supplier_id}/risk`
- `GET /api/v1/finance/summary`
- `GET /api/v1/finance/budget-variance`
- `GET /api/v1/sales/summary`
- `GET /api/v1/inventory/summary`
- `GET /api/v1/invoices/matching`
- `GET /api/v1/processes/variants`
- `GET /api/v1/processes/bottlenecks`
- `GET /api/v1/data-quality/results`
- `GET /api/v1/data-products`
- `GET /api/v1/models/metrics`
- `POST /api/v1/assistant/query`

## Example

```bash
curl http://127.0.0.1:8000/api/v1/kpis
curl -X POST http://127.0.0.1:8000/api/v1/assistant/query -H "Content-Type: application/json" -d "{\"question\":\"What was our procurement spend last month?\"}"
```

Analytical endpoints are read-only. The assistant accepts only approved questions and rejects administrative SQL keywords.
