from pyspark.sql import SparkSession
from pyspark.sql.functions import col, window, avg, min, max, count
import sys

def main():
    if len(sys.argv) < 3:
        print("Usage: silver_to_gold.py <silver_path> <gold_path>")
        sys.exit(1)

    silver_path = sys.argv[1]
    gold_path = sys.argv[2]

    spark = SparkSession.builder \
        .appName("SilverToGold") \
        .getOrCreate()

    # Read Silver Parquet
    df_silver = spark.read.parquet(silver_path)

    # Aggregations: Hourly averages per sensor
    df_gold = df_silver.groupBy(
        window(col("event_ts"), "1 hour"),
        col("sensor_id"),
        col("unit")
    ).agg(
        avg("value").alias("avg_value"),
        min("value").alias("min_value"),
        max("value").alias("max_value"),
        count("*").alias("reading_count")
    ).withColumn("window_start", col("window.start")) \
     .withColumn("window_end", col("window.end")) \
     .drop("window")

    # Write to Gold as Parquet (or BigQuery)
    df_gold.write \
        .mode("overwrite") \
        .parquet(gold_path)

    print(f"Successfully aggregated data from {silver_path} to {gold_path}")
    spark.stop()

if __name__ == "__main__":
    main()
