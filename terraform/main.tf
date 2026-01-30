terraform {
  required_version = ">= 1.0"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }
  }
}

variable "project_id" {
  description = "The GCP Project ID"
  type        = string
}

variable "region" {
  description = "GCP region"
  type        = string
  default     = "asia-east1"
}

provider "google" {
  project = var.project_id
  region  = var.region
}

# GCS Buckets for Medallion Architecture
resource "google_storage_bucket" "bronze" {
  name     = "${var.project_id}-dataproc-bronze"
  location = var.region
  force_destroy = true
}

resource "google_storage_bucket" "silver" {
  name     = "${var.project_id}-dataproc-silver"
  location = var.region
  force_destroy = true
}

resource "google_storage_bucket" "gold" {
  name     = "${var.project_id}-dataproc-gold"
  location = var.region
  force_destroy = true
}

resource "google_storage_bucket" "spark_assets" {
  name     = "${var.project_id}-dataproc-assets"
  location = var.region
  force_destroy = true
}

# BigQuery Dataset
resource "google_bigquery_dataset" "analytics" {
  dataset_id = "iot_analytics"
  location   = var.region
}

# BigQuery External Table for Gold Layer
resource "google_bigquery_table" "gold_table" {
  dataset_id = google_bigquery_dataset.analytics.dataset_id
  table_id   = "hourly_stats"
  deletion_protection = false

  external_data_configuration {
    autodetect    = false # Set to false to use explicit schema
    source_format = "PARQUET"
    source_uris   = ["gs://${google_storage_bucket.gold.name}/data/*.parquet"]
    
    schema = jsonencode([
      { name = "window_start",   type = "TIMESTAMP", mode = "NULLABLE" },
      { name = "window_end",     type = "TIMESTAMP", mode = "NULLABLE" },
      { name = "sensor_id",      type = "STRING",    mode = "NULLABLE" },
      { name = "unit",           type = "STRING",    mode = "NULLABLE" },
      { name = "avg_value",      type = "FLOAT",     mode = "NULLABLE" },
      { name = "min_value",      type = "FLOAT",     mode = "NULLABLE" },
      { name = "max_value",      type = "FLOAT",     mode = "NULLABLE" },
      { name = "reading_count",  type = "INTEGER",   mode = "NULLABLE" }
    ])
  }

  depends_on = [google_storage_bucket.gold]
}
