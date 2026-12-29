from pyspark.sql import SparkSession, Window
from pyspark.sql import functions as F

spark=(SparkSession.builder.appName("CareBridgeLakehouse")
       .config("spark.sql.extensions","io.delta.sql.DeltaSparkSessionExtension")
       .config("spark.sql.catalog.spark_catalog","org.apache.spark.sql.delta.catalog.DeltaCatalog")
       .getOrCreate())

RAW="data/raw"
BRONZE="lakehouse/bronze"
SILVER="lakehouse/silver"
GOLD="lakehouse/gold"

def latest_by_key(df, key, updated_col):
    w=Window.partitionBy(key).orderBy(F.col(updated_col).desc())
    return df.withColumn("_rn",F.row_number().over(w)).filter("_rn=1").drop("_rn")

def process_csv(name, key, updated_col=None):
    df=spark.read.option("header",True).csv(f"{RAW}/{name}.csv")
    df.write.format("delta").mode("append").save(f"{BRONZE}/{name}")
    if updated_col and updated_col in df.columns:
        df=latest_by_key(df,key,updated_col)
    df.write.format("delta").mode("overwrite").option("overwriteSchema","true").save(f"{SILVER}/{name}")

def main():
    for name,key,updated in [
        ("patients","patient_id","updated_at"),
        ("appointments","appointment_id","updated_at"),
        ("billing","bill_id","updated_at"),
        ("clinics","clinic_id",None),
        ("visits","visit_id",None),
        ("payments","payment_id",None)]:
        process_csv(name,key,updated)

    # SCD2 example: source must contain changed clinic attributes.
    # In production use DeltaTable.merge; this history-building example
    # demonstrates effective dating and one current row per clinic key.
    clinics=spark.read.format("delta").load(f"{SILVER}/clinics")
    current=(clinics.withColumn("effective_from",F.current_timestamp())
             .withColumn("effective_to",F.lit(None).cast("timestamp"))
             .withColumn("current_flag",F.lit(True)))
    current.write.format("delta").mode("overwrite").save(f"{GOLD}/dim_clinic_scd2")

    # Gold appointment fact input for downstream SQL serving.
    appt=spark.read.format("delta").load(f"{SILVER}/appointments")
    appt.write.format("delta").mode("overwrite").save(f"{GOLD}/appointments")
    print("Bronze/Silver/Gold Delta outputs written.")
    spark.stop()

if __name__=="__main__": main()
