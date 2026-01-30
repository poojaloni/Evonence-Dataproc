#!/bin/bash

# Configuration - Replace with your values
PROJECT_ID="YOUR_PROJECT_ID"
REGION="asia-east1"
BUCKET_BRONZE="${PROJECT_ID}-dataproc-bronze"
BUCKET_SILVER="${PROJECT_ID}-dataproc-silver"
BUCKET_GOLD="${PROJECT_ID}-dataproc-gold"
BUCKET_ASSETS="${PROJECT_ID}-dataproc-assets"

# Determine Base Directory (works even if called from scripts/)
BASE_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )/.." && pwd )"

echo "----------------------------------------------------"
echo "Starting Advanced Dataproc Lakehouse Pipeline"
echo "BASE_DIR: $BASE_DIR"
echo "----------------------------------------------------"

# 1. Upload Spark scripts to GCS Assets bucket
echo "[1/4] Uploading Spark scripts to gs://${BUCKET_ASSETS}..."
gsutil cp "${BASE_DIR}/spark/bronze_to_silver.py" "gs://${BUCKET_ASSETS}/code/"
gsutil cp "${BASE_DIR}/spark/silver_to_gold.py" "gs://${BUCKET_ASSETS}/code/"

# 2. Run Data Simulation
echo "[2/4] Generating IoT Data..."
python3 "${BASE_DIR}/scripts/simulate_data.py" --project_id "${PROJECT_ID}" --bucket "${BUCKET_BRONZE}" --records 500

# 3. Submit Bronze -> Silver Batch
echo "[3/4] Submitting Bronze to Silver Dataproc Batch..."
gcloud dataproc batches submit pyspark "gs://${BUCKET_ASSETS}/code/bronze_to_silver.py" \
    --project="${PROJECT_ID}" \
    --region="${REGION}" \
    --batch="bronze-to-silver-$(date +%s)" \
    -- "gs://${BUCKET_BRONZE}/raw/*.json" "gs://${BUCKET_SILVER}/data/"

# 4. Submit Silver -> Gold Batch
echo "[4/4] Submitting Silver to Gold Dataproc Batch..."
gcloud dataproc batches submit pyspark "gs://${BUCKET_ASSETS}/code/silver_to_gold.py" \
    --project="${PROJECT_ID}" \
    --region="${REGION}" \
    --batch="silver-to-gold-$(date +%s)" \
    -- "gs://${BUCKET_SILVER}/data/" "gs://${BUCKET_GOLD}/data/"

echo "----------------------------------------------------"
echo "Pipeline Submission Complete!"
echo "Monitor progress in GCP Console: https://console.cloud.google.com/dataproc/batches?project=${PROJECT_ID}"
echo "----------------------------------------------------"
