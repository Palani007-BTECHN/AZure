# Pavan – Metadata-Driven Ingestion

## Ownership
Implement the ADF ingestion pattern or a reproducible local equivalent for at least three datasets. Include parameterized source paths, metadata/configuration, full and incremental load behavior, watermark handling, bounded retries and run logging.

## Run locally
```bash
python -m pip install -r requirements.txt
python src/ingest.py --source appointments --mode full
python src/ingest.py --source billing --mode incremental
```

## Azure deliverables
Document linked services, datasets, pipeline parameters, triggers, dependencies and success/failure branches. If Azure is unavailable, clearly label the local simulation and map each component to ADF.
