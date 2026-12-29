# Palani – Lakehouse Foundation & Data Quality

## Ownership
- Create the CareBridge project structure and Bronze / Silver / Gold zones.
- Generate synthetic source data only (never real patient data).
- Validate required keys, timestamps, referential integrity and financial values.
- Quarantine invalid rows with rejection reasons.
- Produce batch-level quality scorecards and source-to-target reconciliation.
- Integrate the four members' modules and maintain the root README.

## Run locally
```bash
python -m pip install -r requirements.txt
python src/generate_synthetic_data.py --output data/raw --rows 1000
python src/quality_checks.py --input data/raw --output data/quality
```

## Integration contract
Use the shared dataset names and columns from the hackathon PDF:
`patients.csv`, `appointments.csv`, `visits.csv`, `billing.csv`, `payments.csv`, `clinics.csv`, and `cdc_changes.json`.
Keep raw source files unchanged. Write validation outputs separately.
The Azure mapping is ADLS Gen2 landing/raw, validated/silver and curated/gold.
