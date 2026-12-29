"""CareBridge: PySpark standardisation + Delta Lake MERGE, CDC and SCD Type 2.

PySpark does the transformations. Delta tables are written with the `deltalake`
(delta-rs) library, so this runs locally without the Spark Delta JARs.
This is a local run, not an Azure/Databricks deployment. All data is synthetic.

Usage: python src/local_demo.py <raw_csv_folder>
"""
import shutil
import sys
from pathlib import Path

import pandas as pd
from deltalake import DeltaTable, write_deltalake
from pyspark.sql import SparkSession, Window
from pyspark.sql import functions as F

RAW = Path(sys.argv[1])
LAKE, OUT = Path("lakehouse"), Path("outputs")
shutil.rmtree(LAKE, ignore_errors=True)
OUT.mkdir(exist_ok=True)

spark = SparkSession.builder.appName("CareBridge").master("local[*]").getOrCreate()
spark.sparkContext.setLogLevel("ERROR")


def save(df, name):
    """Write one result as CSV for submission."""
    df.to_csv(OUT / f"{name}.csv", index=False)
    print(f"\n--- {name} ---\n{df.head(10).to_string(index=False)}")


def table(path):
    return DeltaTable(str(path)).to_pandas()


# 1. BRONZE: raw patients plus deliberately messy duplicates (newer and lower-case).
raw = spark.read.option("header", True).csv(str(RAW / "patients.csv"))
dupes = (raw.limit(5)
         .withColumn("city", F.lit("  mysuru "))
         .withColumn("updated_at", F.lit("2026-12-20T09:00:00Z")))
bronze = raw.unionByName(dupes)
write_deltalake(str(LAKE / "bronze/patients"), bronze.toPandas())

# 2. SILVER: standardise, then keep only the latest row per patient.
latest = Window.partitionBy("patient_id").orderBy(F.col("updated_at").desc())
silver = (bronze
          .withColumn("patient_id", F.upper(F.trim("patient_id")))
          .withColumn("city", F.initcap(F.trim("city")))
          .withColumn("source_system", F.lower(F.trim("source_system")))
          .withColumn("updated_at", F.to_timestamp("updated_at"))
          .withColumn("_rn", F.row_number().over(latest))
          .filter("_rn = 1").drop("_rn")
          .orderBy("patient_id")).toPandas()
silver["seq"] = 0              # last applied CDC sequence number
silver["is_deleted"] = False   # soft-delete flag
target = str(LAKE / "silver/patients")
write_deltalake(target, silver)
save(pd.DataFrame([{"bronze_rows": bronze.count(), "silver_rows": len(silver),
                    "duplicates_removed": bronze.count() - len(silver)}]), "1_dedup_summary")

# 3. CDC: INSERT / UPDATE / DELETE, including one stale and one repeated-key event.
base = silver.set_index("patient_id")


def event(seq, op, pid, **changes):
    row = base.loc[pid].to_dict() if pid in base.index else dict(
        full_name=f"Synthetic Patient {int(pid[1:])}", date_of_birth="1990-01-01",
        city="Pune", registration_date="2026-12-28", source_system="partner",
        updated_at=silver["updated_at"].max(), is_deleted=False)
    row.update(changes, patient_id=pid, seq=seq, operation=op)
    return row


events = pd.DataFrame([
    event(1, "UPDATE", "P0000001", city="Chennai"),
    event(2, "UPDATE", "P0000001", city="Hyderabad"),  # newer, must win
    event(1, "UPDATE", "P0000002", city="Pune"),
    event(1, "DELETE", "P0000003", is_deleted=True),
    event(1, "INSERT", "P0001001"),
    event(0, "UPDATE", "P0000004", city="Pune"),       # stale, must be ignored
])[list(silver.columns) + ["operation"]]
save(events[["seq", "operation", "patient_id", "city"]], "2_cdc_events")

# Keep the highest sequence per key so MERGE sees one source row per target row.
source = (events.sort_values("seq").drop_duplicates("patient_id", keep="last")
          .drop(columns="operation"))

# 4. MERGE (upsert): update only if newer, insert if the key is new.
metrics = (DeltaTable(target)
           .merge(source, "t.patient_id = s.patient_id",
                  source_alias="s", target_alias="t")
           .when_matched_update_all(predicate="s.seq > t.seq")
           .when_not_matched_insert_all()
           .execute())
save(pd.DataFrame([{k: metrics[k] for k in (
    "num_source_rows", "num_target_rows_updated", "num_target_rows_inserted")}]),
    "3_merge_metrics")
keys = list(events.patient_id.unique())
after = table(target).query("patient_id in @keys").sort_values("patient_id")
save(after[["patient_id", "city", "seq", "is_deleted"]], "4_silver_after_cdc")

# 5. SCD TYPE 2: clinic dimension keeps history.
dim_path = str(LAKE / "gold/dim_clinic_scd2")
dim = spark.read.option("header", True).csv(str(RAW / "clinics.csv")).toPandas()
dim["effective_from"] = pd.Timestamp("2026-01-01", tz="UTC")
dim["effective_to"] = pd.Series([pd.NaT] * len(dim), dtype="datetime64[us, UTC]")
dim["current_flag"] = True
write_deltalake(dim_path, dim)

# C001 moves city. Close the old version, then append the new one.
now = pd.Timestamp("2026-12-29", tz="UTC")
new = dim[dim.clinic_id == "C001"].assign(city="Mysuru", effective_from=now)
(DeltaTable(dim_path)
 .merge(new, "t.clinic_id = s.clinic_id AND t.current_flag = true",
        source_alias="s", target_alias="t")
 .when_matched_update({"effective_to": "s.effective_from", "current_flag": "false"})
 .execute())
write_deltalake(dim_path, new, mode="append")

history = table(dim_path).sort_values(["clinic_id", "effective_from"])
assert history[history.current_flag].clinic_id.is_unique
save(history[["clinic_id", "city", "effective_from", "effective_to", "current_flag"]],
     "5_scd2_clinic_history")

# 6. GOLD: active patients per city.
active = table(target).query("is_deleted == False")
save(active.groupby("city").size().reset_index(name="active_patients"), "6_gold_patients_by_city")

# Delta transaction log as proof of each operation.
save(pd.DataFrame([{"table": n, "version": h["version"], "operation": h["operation"]}
                   for n, p in (("silver_patients", target), ("dim_clinic", dim_path))
                   for h in DeltaTable(p).history()]), "7_delta_history")
spark.stop()
