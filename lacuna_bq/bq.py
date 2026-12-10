from __future__ import annotations

import json
import os

from google.cloud import bigquery
from google.oauth2 import service_account


def client(cfg: dict) -> bigquery.Client:
    """Local: Application Default Credentials. Railway: service account JSON in GCP_SA_JSON."""
    sa = os.environ.get("GCP_SA_JSON")
    if sa:
        creds = service_account.Credentials.from_service_account_info(
            json.loads(sa), scopes=["https://www.googleapis.com/auth/cloud-platform"])
        return bigquery.Client(project=cfg["gcp_project"], location=cfg["bq_location"], credentials=creds)
    return bigquery.Client(project=cfg["gcp_project"], location=cfg["bq_location"])


def ensure_datasets(bq: bigquery.Client, cfg: dict) -> None:
    for name in cfg["datasets"].values():
        ds = bigquery.Dataset(f"{cfg['gcp_project']}.{name}")
        ds.location = cfg["bq_location"]
        bq.create_dataset(ds, exists_ok=True)


def load_rows(bq: bigquery.Client, table: str, rows: list[dict], schema: list,
              partition_field: str | None = None, mode: str = "append",
              partition_day: str | None = None) -> int:
    """mode: "append"; "truncate" replaces the whole table; "partition" replaces only
    partition_day (YYYY-MM-DD), so running twice on the same day does not duplicate rows."""
    if not rows:
        return 0
    disposition = "WRITE_APPEND" if mode == "append" else "WRITE_TRUNCATE"
    cfg = bigquery.LoadJobConfig(schema=schema, write_disposition=disposition)
    if partition_field:
        cfg.time_partitioning = bigquery.TimePartitioning(field=partition_field)
    target = table
    if mode == "partition":
        if not partition_day:
            raise ValueError("partition mode needs partition_day")
        target = f"{table}${partition_day.replace('-', '')}"
    bq.load_table_from_json(rows, target, job_config=cfg).result()
    return len(rows)
