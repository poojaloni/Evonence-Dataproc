from pyspark.sql import SparkSession
from pyspark.sql.functions import col, to_timestamp, current_timestamp, year, month, day
from pyspark.sql.types import StructType, StructField, StringType, DoubleType, TimestampType
import sys

def main():
    if len(sys.argv) < 3:
        print("Usage: bronze_to_silver.py <bronze_path> <silver_path>")
        sys.exit(1)

    bronze_path = sys.argv[1]
    silver_path = sys.argv[2]

    spark = SparkSession.builder \
        .appName("BronzeToSilver") \
        .getOrCreate()

    # Define Schema for Raw IoT Data
    schema = StructType([
        StructField("sensor_id", StringType(), True),
        StructField("timestamp", StringType(), True),
        StructField("value", DoubleType(), True),
        StructField("unit", StringType(), True),
        StructField("status", StringType(), True),
        StructField("metadata", StructType([
            StructField("firmware", StringType(), True),
            StructField("location", StringType(), True)
        ]), True)
    ])

    # Read Raw JSON
    df_raw = spark.read.schema(schema).json(bronze_path)

    # Transformations:
    # 1. Parse timestamp
    # 2. Add ingestion audit columns
    # 3. Flatten metadata if needed (optional)
    df_cleaned = df_raw.withColumn("event_ts", to_timestamp(col("timestamp"))) \
                       .withColumn("ingestion_ts", current_timestamp()) \
                       .withColumn("p_year", year(col("event_ts"))) \
                       .withColumn("p_month", month(col("event_ts"))) \
                       .withColumn("p_day", day(col("event_ts"))) \
                       .drop("timestamp")

    # Write to Silver as Partitioned Parquet
    df_cleaned.write \
        .mode("append") \
        .partitionBy("p_year", "p_month", "p_day") \
        .parquet(silver_path)

    print(f"Successfully processed data from {bronze_path} to {silver_path}")
    spark.stop()

if __name__ == "__main__":
    main()
