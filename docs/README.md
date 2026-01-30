# Advanced GCP Dataproc Data Lakehouse

This project implements a production-ready **Medallion Architecture** (Bronze, Silver, Gold) using **Dataproc Serverless** on Google Cloud Platform. It processes simulated IoT sensor data from raw JSON to aggregated business insights.


## Project Structure

- `terraform/`: Infrastructure as Code to provision GCP resources.
- `spark/`: PySpark jobs for data processing.
- `scripts/`: Data simulation and job orchestration scripts.
- `docs/`: Additional documentation and testing patterns.

## Prerequisites

1.  **GCP Project**: An active Google Cloud Project with Billing enabled.
2.  **Tools Installed**:
    - [Google Cloud SDK (gcloud)](https://cloud.google.com/sdk/docs/install)
    - [Terraform](https://developer.hashicorp.com/terraform/downloads)
    - Python 3.9+
3.  **Permissions**: Owner or Editor role on the project.

## Implementation Steps

### 1. Infrastructure Setup
If you are running this in a **GCP Lab** (like Google Cloud Skills Boost), follow the **[LAB_GUIDE.md](file:///c:/Users/pooja/Downloads/New%20folder/advanced-dataproc-lakehouse/LAB_GUIDE.md)** for 19 granular micro-steps.

For general environments:
Navigate to the `terraform/` directory and initialize:
```bash
cd terraform
terraform init
terraform apply -var="project_id=YOUR_PROJECT_ID"
```

### 2. Configure project
Open `scripts/submit_jobs.sh` and replace `YOUR_PROJECT_ID` with your actual GCP Project ID.

### 3. Run the Pipeline
The `submit_jobs.sh` script automates the entire flow:
```bash
chmod +x scripts/submit_jobs.sh
./scripts/submit_jobs.sh
```

## Testing & Verification Patterns

### Pattern 1: Data Integrity
- **Check**: Compare record counts in Bronze JSON vs. Silver Parquet.
- **Expected**: Count should match 1:1 unless duplicates were found.

### Pattern 2: Schema Validation
- **Check**: Run `gsutil cat gs://YOUR_PROJECT_ID-dataproc-silver/data/_SUCCESS` to ensure the job finished successfully.
- **Check**: Use BigQuery to query the Gold layer:
  ```sql
  SELECT * FROM `iot_analytics.hourly_stats` LIMIT 10;
  ```

### Pattern 3: Performance
- Monitor the **Dataproc Batch** details for execution time and resource utilization.

## Troubleshooting
- **IAM Permission Denied**: Ensure the Dataproc Service Account has `storage.objectAdmin` and `dataproc.worker`.
- **Quota Exceeded**: Check CPU/RAM quotas for Dataproc Serverless in your region.

# Advanced Dataproc Lakehouse Architecture

This document provides a detailed overview of the system architecture for the **Advanced GCP Dataproc Lakehouse** project.

## Component Breakdown

### 1. Data Ingestion (Bronze Layer)
*   **Component**: `scripts/simulate_data.py`
*   **Function**: Generates synthetic IoT sensor data (JSON format) and uploads it to the Bronze GCS bucket. This represents the "Raw" landing zone.

### 2. Processing (Silver Layer)
*   **Component**: `spark/bronze_to_silver.py` (Dataproc Serverless)
*   **Function**: Reads JSON from Bronze, enforces a strict schema, adds transformation timestamps, and partitions the data by year/month/day. 
*   **Output**: Compressed Parquet files in the Silver GCS bucket.

### 3. Business Logic (Gold Layer)
*   **Component**: `spark/silver_to_gold.py` (Dataproc Serverless)
*   **Function**: Aggregates the Silver data (hourly averages, min/max values) to create business-ready metrics.
*   **Output**: High-performance Parquet files in the Gold GCS bucket.

### 4. Analytics (BigQuery)
*   **Component**: BigQuery External Table (`hourly_stats`)
*   **Function**: Provides a SQL interface to the Parquet files in the Gold layer without moving the data. This follows the **Data Lakehouse** pattern.

### 5. Infrastructure (Terraform)
*   **Function**: Automates the provisioning of all buckets, datasets, and IAM permissions to ensure a repeatable environment.


# Step-by-Step Implementation Guide

Follow these micro-steps to implement the **Advanced Dataproc Lakehouse** project once your GCP lab has started.

---

### Phase 1: Environment Preparation (Cloud Shell)

1.  **Open Cloud Shell**: Click the "Activate Cloud Shell" button in the top right of the GCP Console.
2.  **Set Project Variable**:
    ```bash
    export PROJECT_ID=$(gcloud config get-value project)
    export PROJECT_NUMBER=$(gcloud projects describe $PROJECT_ID --format="value(projectNumber)")
    echo "Using Project: $PROJECT_ID ($PROJECT_NUMBER)"
    ```
3.  **Grant Required Permissions (UNIVERSAL FIX)**:
    Lab environments often have strict IAM. Run this block to fix the "Permission Denied" errors:
    ```bash
    # Get Project Number automatically
    export PROJECT_NUMBER=$(gcloud projects describe $PROJECT_ID --format="value(projectNumber)")
    export DATAPROC_SA="service-$PROJECT_NUMBER@dataproc-accounts.iam.gserviceaccount.com"

    # Grant all required roles to the Dataproc Service Account
    for role in "roles/dataproc.serviceAgent" "roles/storage.admin" "roles/dataproc.worker" "roles/bigquery.admin"; do
      gcloud projects add-iam-policy-binding $PROJECT_ID \
          --member="serviceAccount:$DATAPROC_SA" --role="$role" --quiet
    done

    # Also grant your own student account the ability to use the policy
    export STUDENT_USER=$(gcloud config get-value account)
    gcloud iam service-accounts add-iam-policy-binding "$DATAPROC_SA" \
        --member="user:$STUDENT_USER" --role="roles/iam.serviceAccountUser" --quiet
    ```
4.  **Create Project Folder**:
    ```bash
    mkdir -p ~/advanced-dataproc-lakehouse
    cd ~/advanced-dataproc-lakehouse
    ```
4.  **Upload Project Files**: (Assuming you are using the files I provided)
    - You can use the Cloud Shell Editor to create the files or copy them from the provided folders.

---

### Phase 2: Infrastructure Deployment (Terraform)

5.  **Navigate to Terraform folder**:
    ```bash
    cd ~/advanced-dataproc-lakehouse/terraform
    ```
6.  **Initialize Terraform**:
    ```bash
    terraform init
    ```
7.  **Create Execution Plan**:
    ```bash
    terraform plan -var="project_id=$PROJECT_ID"
    ```
8.  **Apply Infrastructure**:
    ```bash
    terraform apply -var="project_id=$PROJECT_ID" -auto-approve
    ```
    *Wait for the 4 buckets, the BigQuery dataset, and the `hourly_stats` table to be created.*

---

### Phase 3: Prepare Spark Assets

9.  **Move to Spark folder**:
    ```bash
    cd ~/advanced-dataproc-lakehouse/spark
    ```
10. **Define Asset Bucket Name**:
    ```bash
    export ASSETS_BUCKET="${PROJECT_ID}-dataproc-assets"
    ```
11. **Upload PySpark Scripts to GCS**:
    ```bash
    gsutil cp bronze_to_silver.py gs://${ASSETS_BUCKET}/code/
    gsutil cp silver_to_gold.py gs://${ASSETS_BUCKET}/code/
    ```

---

### Phase 4: Data Ingestion & Pipeline Execution

12. **Install Required Python Libraries**:
    ```bash
    pip install -r ~/advanced-dataproc-lakehouse/requirements.txt
    ```
13. **Generate Sample Data**:
    ```bash
    python3 ~/advanced-dataproc-lakehouse/scripts/simulate_data.py \
      --project_id $PROJECT_ID \
      --bucket "${PROJECT_ID}-dataproc-bronze" --records 500
    ```
14. **Configure Submission Script**:
    ```bash
    sed -i "s/YOUR_PROJECT_ID/$PROJECT_ID/g" ~/advanced-dataproc-lakehouse/scripts/submit_jobs.sh
    chmod +x ~/advanced-dataproc-lakehouse/scripts/submit_jobs.sh
    ```
15. **Run the Full Pipeline**:
    ```bash
    ~/advanced-dataproc-lakehouse/scripts/submit_jobs.sh
    ```

---

### Phase 5: Verification

16. **Monitor Jobs**: Navigate to **Dataproc > Batches** in the GCP Console to see the jobs running.
17. **Check GCS Storage**: Ensure Parquet files appear in the `silver` and `gold` buckets.
18. **Verify in BigQuery**:
    - Open the BigQuery Console.
    - Run the following query (replace `PROJECT_ID`):
    ```sql
    SELECT * FROM `iot_analytics.hourly_stats` ORDER BY window_start DESC LIMIT 10;
    ```

---

### Phase 6: Cleanup (Optional/Post-Lab)

19. **Destroy Resources**:
    ```bash
    cd ~/advanced-dataproc-lakehouse/terraform
    terraform destroy -var="project_id=$PROJECT_ID" -auto-approve
    ```
