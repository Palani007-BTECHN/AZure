# Security, monitoring, governance and lineage

## Security design and status

| Identity | ADLS Gen2 / Unity Catalog | Azure SQL |
|---|---|---|
| Ingestion managed identity (Entra ID) | Scoped write + traverse on landing only; no read of patient history or write to curated zone | No SQL access required |
| Transformation managed identity | Read landing; write/read validated and curated; scoped catalog/schema/table privileges | cb_transformation: read/write required serving and audit tables |
| Analyst Entra group | No landing or validated access; curated approved views only where needed | cb_analytics: SELECT reporting schema; no direct base reads or writes |

Set Azure storage roles only on the relevant container; use directory ACLs and execute/traverse permission for granular paths. Do not grant broad storage data roles that override the planned path restriction. Prefer managed identity for ADF/Databricks/Azure SQL, Entra group membership and Unity Catalog grants on approved catalogs/schemas/views. Provision a least-privilege deployment identity separately from runtime roles. Keep Key Vault secret access scoped to the identity that needs a secret; use managed identity where possible. Do not store connection strings, PATs, passwords or keys in git.

**Privacy:** full_name, date_of_birth and payment_reference are excluded from SQL serving and reporting views, not merely visually hidden. Synthetic patient IDs are necessary for frequency analysis; real IDs would need pseudonymisation, restricted access and disclosure review. Source synthetic patients.csv is deliberately not loaded into this serving module. No real patient information.

Azure scripts: run serving.sql then security.sql on a clean development Azure SQL database, using a database owner. Add only verified Entra users to the specified roles. The included test user has no login; run its allow/deny checks only in a test database. The Python SQLite authorizer demonstrates the same allow-view/deny-direct access policy (not a replacement for Azure identity controls); see test 07. Restrict OS/file access to the SQLite database. It is not production security.

## Monitoring design

| Signal | Evidence or source | Suggested alert condition | Action |
|---|---|---|---|
| Failed pipeline | ADF Monitor / pipeline_run.status | Any FAILED | Investigate batch ID; stop publication; restart documented stage |
| Duration | ADF duration / run log | Exceeds 2x measured baseline | Inspect skew, slow copy or SQL load |
| Retries | ADF activity retries, pipeline_run.retry_count | Retries >= 3 | Escalate after bounded retries |
| Data freshness | Latest successful batch completion | Older than 24 hours for daily feed | Alert upstream owner |
| Critical quality / reconciliation | Per-batch source and curated comparisons | Count/amount mismatch or any critical rejection | Block Gold/SQL publication |
| Reconciliation anomalies | KPI 04 | Unexpected overpaid/cancelled-with-success payment | Review billing correction/refund |
| Privacy violation | Azure SQL auditing / denied access | Unexpected denied or suspicious access | Review Entra membership and audit |

Suggested operational targets are design choices, not measured production SLAs. ADF Monitor and Azure Monitor Diagnostic Settings should send run and activity logs to a Log Analytics workspace; use alert rules and an action group. Enable SQL auditing and storage diagnostic logs with restricted access. The executed equivalent is evidence/demo/run_log.json, reconciliation.json and evidence/failure_recovery_results.json. Each drill has an independent run ID and observed timestamp.

## Data lineage

Logical production chain:
Source CSV / operational snapshot -> immutable ADLS landing (source, ingest date, batch, checksum)
-> Bronze Delta (source lineage metadata) -> validated Silver table (business key, source sequence and batch)
-> Gold validated billing/visit/clinic -> serving tables -> reporting views -> monthly revenue KPI.

Example executed trace: evidence/demo/lineage_example.json contains a non-cancelled bill key, exact source filename, SHA-256 checksum, batch ID and amount from local serving. Join fact_billing.visit_id to fact_visit, then clinic_id to dim_clinic; SQL query 03 aggregates net_amount by month and clinic. The file checksum is for the generated snapshot read in this run, not an ADLS/Delta transaction. Integrate upstream bronze/silver/gold version metadata in production; it is not available from the local CSV input.

Reconciliation compares physical row counts and monetary totals, including cancelled bills, between the input and target. KPI 03/06 exclude cancelled bills; KPI 04 flags cancelled ones for review. In production validate accepted/rejected/duplicate/late-arriving counts upstream and block publication on critical gates. The local loader assumes validated curated snapshots; PK/FK/check constraints, column validation and financial reconciliation abort its transaction on failure.

## Retention and audit

Proposed training defaults: retain synthetic raw and run metadata for 30 days, Gold snapshots and audit evidence for 90 days; adjust to team/company policy. Archive/delete according to approved lifecycle rules, keep only necessary reporting attributes, restrict audit data, and track production Delta time-travel retention before vacuum. Access reviews, encryption at rest/in transit, private network access, and log access controls are deployment design, not cloud resources created here. This exercise is not healthcare compliance certification.
