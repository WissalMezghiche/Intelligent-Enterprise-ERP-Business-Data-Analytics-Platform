# Security and Privacy Guide

## Current demonstration controls

- Synthetic data only
- Read-only analytical queries
- Parameterized SQL
- Assistant input validation and forbidden-keyword checks
- Query result limits
- Environment-variable configuration
- No committed secrets
- Demonstration role views clearly labeled as non-production authorization

## Required controls for a real enterprise deployment

- Enterprise identity provider and role-based access control
- Secrets manager
- Network isolation and TLS
- Audit logging
- Data classification enforcement
- Encryption at rest
- Vulnerability scanning
- Change management
- Personal-data minimization and retention rules

The current public demo is not a production security boundary.
