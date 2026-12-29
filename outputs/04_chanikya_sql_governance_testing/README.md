# Chanikya – SQL Analytics, Governance & Recovery Testing

## Ownership
Publish trusted reporting tables/views and at least six business queries. Design role separation and sensitive-field masking/exclusion. Execute at least five failure-injection/recovery scenarios and capture evidence (logs/screenshots). Document monitoring, lineage and retention.

## Run SQL
Run `sql/serving.sql` and `sql/analytics.sql` in Azure SQL Database or a compatible SQL engine after loading the curated tables. Adjust schema names if the integration team uses different names.

## Important
Analytics-facing outputs must not expose `full_name` or `date_of_birth`. Use synthetic data only. Never commit secrets, tokens, keys or real patient information.
