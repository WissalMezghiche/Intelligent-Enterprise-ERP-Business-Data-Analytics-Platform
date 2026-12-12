# Architecture Diagrams

## 1. System context

```mermaid
flowchart LR
  Analyst[Business analyst] --> UI[EnterpriseIQ Streamlit]
  Engineer[Data engineer] --> API[FastAPI]
  UI --> Services[Shared service layer]
  API --> Services
  Services --> DuckDB[(DuckDB warehouse)]
  Generator[Synthetic ERP generator] --> DuckDB
```

## 2. High-level solution architecture

```mermaid
flowchart TB
  Gen[Synthetic ERP generation] --> Raw[Raw CSV/Parquet]
  Raw --> Bronze[Bronze]
  Bronze --> Silver[Silver + quarantine]
  Silver --> Gold[Gold star schemas]
  Gold --> KPI[KPI registry]
  Gold --> ML[ML services]
  Gold --> PM[Process mining]
  KPI --> Svc[Service layer]
  ML --> Svc
  PM --> Svc
  Svc --> UI[Streamlit]
  Svc --> API[FastAPI]
```

## 3. Medallion architecture

```mermaid
flowchart LR
  Raw[Raw extracts] --> Bronze[Bronze immutable]
  Bronze --> Silver[Silver validated]
  Silver --> Gold[Gold products]
  Silver --> Q[Quarantine]
```

## 4. Data pipeline workflow

```mermaid
flowchart TD
  A[Generate synthetic data] --> B[Persist raw files]
  B --> C[Ingest Bronze]
  C --> D[Build Silver]
  D --> E[Build Gold]
  E --> F[Quality checks]
  F --> G[Three-way matching]
  G --> H[Process mining]
  H --> I[Train models]
  I --> J[Publish data products]
```

## 5. Entity-relationship overview

```mermaid
erDiagram
  SUPPLIERS ||--o{ PURCHASE_ORDERS : receives
  PURCHASE_ORDERS ||--|{ PURCHASE_ORDER_ITEMS : contains
  PURCHASE_ORDERS ||--o{ GOODS_RECEIPTS : fulfilled_by
  PURCHASE_ORDERS ||--o{ SUPPLIER_INVOICES : billed_by
  CUSTOMERS ||--o{ SALES_ORDERS : places
  SALES_ORDERS ||--|{ SALES_ORDER_ITEMS : contains
  MATERIALS ||--o{ INVENTORY_MOVEMENTS : moves
  WAREHOUSES ||--o{ INVENTORY_MOVEMENTS : stores
```

## 6. Procurement star schema

```mermaid
flowchart TB
  FP[fact_procurement]
  FP --> DS[dim_supplier]
  FP --> DM[dim_material]
  FP --> DW[dim_warehouse]
  FP --> DL[dim_location]
  FP --> DD[dim_date]
  FP --> DC[dim_cost_center]
```

## 7. Financial star schema

```mermaid
flowchart TB
  FF[fact_finance]
  FF --> DD[dim_date]
  FF --> DC[dim_cost_center]
  FF --> DL[dim_location]
  FF --> DCO[dim_company]
  FF --> DCU[dim_currency]
```

## 8. Purchase-to-Pay

```mermaid
flowchart LR
  PR[Requisition] --> PRA[Approval]
  PRA --> PO[Purchase order]
  PO --> SC[Supplier confirmation]
  SC --> GR[Goods receipt]
  GR --> INV[Invoice]
  INV --> M[Three-way match]
  M --> IA[Invoice approval]
  IA --> PAY[Payment]
```

## 9. Order-to-Cash

```mermaid
flowchart LR
  SO[Sales order] --> CONF[Confirmation]
  CONF --> AVL[Availability check]
  AVL --> SHIP[Shipment]
  SHIP --> CINV[Customer invoice]
  CINV --> CPAY[Customer payment]
```

## 10. Three-way matching

```mermaid
flowchart TD
  PO[Purchase order] --> MATCH[Matching engine]
  GR[Goods receipt] --> MATCH
  INV[Supplier invoice] --> MATCH
  MATCH --> R{Classification}
  R --> M[Matched]
  R --> P[Price discrepancy]
  R --> Q[Quantity discrepancy]
  R --> G[Missing goods receipt]
  R --> D[Duplicate invoice]
  R --> MR[Manual review]
```

## 11. Machine learning lifecycle

```mermaid
flowchart LR
  F[Feature preparation] --> T[Temporal split]
  T --> B[Baseline]
  T --> M[Candidate model]
  B --> E[Evaluation]
  M --> E
  E --> A[Artifact + model card]
```

## 12. Data lineage

```mermaid
flowchart LR
  Raw --> Bronze --> Silver --> Gold --> Product --> KPI
```

## 13. Backend API architecture

```mermaid
flowchart LR
  Client --> FastAPI
  FastAPI --> Schemas[Pydantic schemas]
  FastAPI --> Service[PlatformService]
  Service --> DuckDB
```

## 14. Application components

```mermaid
flowchart TB
  Pages[Streamlit pages] --> UIHelpers[UI layout]
  UIHelpers --> Service
  API --> Service
  Service --> Analytics
  Service --> Assistant
  Service --> Governance
```

## 15. Deployment architecture

```mermaid
flowchart LR
  GH[GitHub repository] --> SCC[Streamlit Community Cloud]
  SCC --> App[app.py]
  App --> LocalWarehouse[Generated DuckDB warehouse]
  Dev[Local laptop] --> App
  Dev --> API[Optional FastAPI]
```

## 16. CI/CD workflow

```mermaid
flowchart LR
  Push --> Install --> Ruff --> Pipeline --> dbt --> Pytest --> Coverage
```

## 17. Data governance architecture

```mermaid
flowchart TB
  Rules[Quality rules] --> Results[quality.results]
  Silver --> Quarantine
  Gold --> Products[Data product catalog]
  Products --> Contracts[YAML/JSON contracts]
  Products --> Lineage
  Results --> Score[Weighted quality score]
```
