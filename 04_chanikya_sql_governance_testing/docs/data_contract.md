# Serving interface and KPI definitions

Load validated CSV exports from the team Gold/Silver (or use a synthetic snapshot locally). Names match Palani's generator. Column mappings are in src/run_demo.py and sql/serving.sql; extra source columns are intentionally dropped. Tables load in FK order: clinics, appointments, visits, billing, payments. IDs must be unique and valid foreign keys. Full serving load is transactional; publish downstream only after critical gates pass. For incremental loads, coordinate with upstream CDC owner: stage business-key/sequence-deduplicated current rows, upsert transactionally, update lineage for changed keys, preserve history in dim_clinic_scd2, and only then advance committed watermark. Do not append corrections as additional billing rows. A fresh local snapshot uses current clinic records with an explicitly supplied snapshot timestamp; historical changes are demonstrated by the isolated SCD2 drill.

Run Azure DDL on a clean development Azure SQL instance, load validated curated exports (ADF Azure SQL sink or bulk staging), verify reconciliation, run analytics.sql as reporting role. Configure Entra managed identities and parameterized linked services; no hardcoded secrets. Actual Azure deployment and live integration are pending.

| Output | Definition | Grain |
|---|---|---|
| 01 daily appointments | Count appointments, all statuses | Date, clinic, city, channel |
| 02 appointment rates | Completed, cancelled, no-show count / all appointments x100; BOOKED included in denominator | Clinic |
| 03 monthly revenue | Sum gross, discount, net from non-cancelled current bills | Month, clinic |
| 04 payment reconciliation | Sum successful payments; balance = net - paid; cancelled bills flagged separately | Bill |
| 05 visit frequency | Count visits using synthetic patient ID | Patient ID |
| 06 clinic scorecard | Independent appointment, visit, non-cancelled bill and net revenue aggregates | Clinic |
| 07 historical clinic lookup | Attributes for effective_from <= as-of < effective_to (exclusive end), null end is current | Clinic |

The source spec does not mandate treatment of cancelled bills or rate denominator, so these explicit policy choices are to be reviewed with the team. Do not interpret synthetic KPI values as real healthcare metrics.
