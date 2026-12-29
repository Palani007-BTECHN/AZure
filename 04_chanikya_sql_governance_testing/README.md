# CareBridge – Member 04 | SQL serving, analytics, governance and recovery

Contributor: Chanikya Gunji. Day 08 Azure Lakehouse Hackathon.

## Deliverables

- Azure SQL Database DDL, reporting views, seven business queries and RBAC script in sql/.
- Reproducible Python/SQLite equivalent in src/ (no third-party dependencies).
- Six executed local fault/recovery tests and one SQL view access simulation in tests/.
- Executed KPI CSVs, run log, source/target reconciliation and source lineage in evidence/.
- Security, monitoring, retention, data contract and deployment design in docs/.

## Reproduce from the repository root

Python 3.10+; the team source generator requires pandas and numpy. Install the
team's requirements if needed. Use synthetic data only.

    python 01_palani_lakehouse_quality/src/generate_synthetic_data.py --output data/raw --rows 15000
    python 04_chanikya_sql_governance_testing/src/run_demo.py --input data/raw --output 04_chanikya_sql_governance_testing/local_run
    python 04_chanikya_sql_governance_testing/tests/test_recovery.py

Choose a fresh output directory for each demo. To connect the actual pipeline,
export validated curated tables as CSVs and pass their directory as --input.
The local demo intentionally used Palani's synthetic generator directly as a
curated snapshot stand-in; it does not claim ADF/Delta integration.
The local_run directory and generated SQLite DB are ignored in git. Saved
evidence CSVs and JSON can be opened without a database.

## Actual validation

- 15,000 appointments, 15,000 visits, 15,000 bills and 15,000 payments loaded from
  the team's deterministic synthetic generator, and 5 clinics.
- 7 analytical queries executed successfully; physical counts and financial
  totals reconciled; clinic scorecard total validated against billing directly.
- 6 recovery drills + 1 security simulation: all passed (see recorded evidence).
- No real Azure resources deployed. Azure T-SQL scripts are implementation
  templates for a clean Azure SQL development database and have not been
  executed against Azure SQL; identity mapping and upstream integration remain.
- Source snapshots contained no CDC history; as-of clinic snapshot and separate
  history/CDC test demonstrate effective dating locally.

## Review order

1. evidence/test_console.txt and failure_recovery_results.json
2. evidence/demo/06_clinic_scorecard.csv, reconciliation.json and run_log.json
3. sql/serving.sql, sql/analytics.sql, sql/security.sql
4. docs/data_contract.md and docs/security_monitoring.md
5. GITHUB_HANDOFF.md
