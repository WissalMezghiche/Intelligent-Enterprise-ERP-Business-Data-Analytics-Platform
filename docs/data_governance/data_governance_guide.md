# Data Governance Guide

## Quality dimensions

- Completeness
- Uniqueness
- Validity
- Consistency
- Referential integrity
- Timeliness

## Score calculation

Each dimension receives a pass rate:

`pass_rate = 1 - failed_records / records_evaluated`

The enterprise score is the weighted sum:

- Completeness 0.20
- Uniqueness 0.20
- Validity 0.20
- Consistency 0.15
- Referential integrity 0.15
- Timeliness 0.10

## Quarantine policy

Invalid records are never silently deleted. Silver processing writes rejected rows to `quality.quarantine` with a rejection reason.

## Data products

Each product has an identifier, owners, classification, schema, quality score, lineage, version, limitations, and KPIs. Contracts are stored as YAML and JSON.

## Lineage

Lineage connects raw extracts, Bronze, Silver, Gold, data products, and KPIs.
