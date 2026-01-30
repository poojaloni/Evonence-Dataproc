import json
import random
import time
import os
from datetime import datetime, timezone
import argparse
from google.cloud import storage

def generate_iot_data(num_records=100):
    sensors = ['TEMP_01', 'TEMP_02', 'HUM_01', 'PRS_01', 'VIB_01']
    data = []
    for _ in range(num_records):
        record = {
            "sensor_id": random.choice(sensors),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "value": round(random.uniform(10.0, 100.0), 2),
            "unit": "Celsius" if "TEMP" in sensors else "Percentage" if "HUM" in sensors else "Pa",
            "status": random.choice(["OK", "WARNING", "ERROR"]),
            "metadata": {
                "firmware": "v1.2.3",
                "location": "Factory_A"
            }
        }
        data.append(record)
    return data

def upload_to_gcs(bucket_name, data, destination_blob_name):
    storage_client = storage.Client()
    bucket = storage_client.bucket(bucket_name)
    blob = bucket.blob(destination_blob_name)
    
    # Write as Newline Delimited JSON
    content = "\n".join([json.dumps(r) for r in data])
    blob.upload_from_string(content)
    print(f"Uploaded {len(data)} records to gs://{bucket_name}/{destination_blob_name}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--project_id", required=True)
    parser.add_argument("--bucket", required=True)
    parser.add_argument("--records", type=int, default=100)
    args = parser.parse_args()

    # Generate and save locally first for validation
    iot_records = generate_iot_data(args.records)
    
    filename = f"iot_data_{int(time.time())}.json"
    
    # Upload to GCS
    try:
        upload_to_gcs(args.bucket, iot_records, f"raw/{filename}")
    except Exception as e:
        print(f"GCS Upload failed (check credentials/permissions): {e}")
        # Save locally as fallback
        with open(filename, "w") as f:
            for r in iot_records:
                f.write(json.dumps(r) + "\n")
        print(f"Saved locally to {filename}")
