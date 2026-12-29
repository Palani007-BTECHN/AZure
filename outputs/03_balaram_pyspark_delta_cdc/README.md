# Balaram – PySpark, Delta Lake, CDC & SCD Type 2

## Ownership
Build standardized Bronze/Silver/Gold transformations, deterministic deduplication, Delta MERGE/upsert, CDC processing and SCD Type 2 history for patient or clinic. Demonstrate schema enforcement/evolution and explain one performance choice.

## Run
Use a Spark environment with Delta Lake configured. Update input/output paths for your environment:
```bash
spark-submit src/lakehouse_job.py
```
The local CSV fallback is intentionally not presented as a deployed Delta Lake implementation. Mark Azure Databricks/Delta components as simulated unless actually deployed.
