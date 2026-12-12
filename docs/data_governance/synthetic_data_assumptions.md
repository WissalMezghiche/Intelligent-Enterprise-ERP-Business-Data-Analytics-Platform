# Synthetic Data Generation Assumptions

- All companies, people, suppliers, customers, and transactions are fictional.
- Generation is deterministic for a given profile and seed.
- Locations are Mannheim, Walldorf, Stuttgart, Karlsruhe, Rotterdam, and Lyon.
- EUR is the primary currency. A minority of supplier documents use USD or GBP and are converted with synthetic daily rates.
- Demand follows a simple seasonal weight by month.
- Supplier reliability influences lead time and quality incidents.
- Partial deliveries, late deliveries, approval delays, price mismatches, quantity mismatches, duplicate invoices, missing goods receipts, and missing timestamps are injected deliberately.
- Ground-truth anomaly labels are stored separately in `data/evaluation` and are not used as model training features.
- Target row counts are planning targets. Actual generated counts are recorded after each pipeline run.
