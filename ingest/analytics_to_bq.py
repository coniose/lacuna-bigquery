"""Own-channel metrics from the YouTube Analytics API into BigQuery.

Tables:
  raw.video_daily     per video per day: views, watch time, average view %, likes, subs gained
  raw.video_traffic   per video: views by traffic source (feed vs search vs external ...)
  raw.channel_daily   whole channel per day, including videos that are no longer in the upload list
Thumbnail impressions/CTR are not in this API; they come later from the YouTube Reporting API.
"""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from google.api_core.exceptions import NotFound  # noqa: E402
from google.cloud import bigquery  # noqa: E402
from googleapiclient.discovery import build  # noqa: E402

from lacuna_bq import auth, bq as bqh, config, uploads  # noqa: E402

DAILY_SCHEMA = [
    bigquery.SchemaField("day", "DATE"),
    bigquery.SchemaField("video_id", "STRING"),
    bigquery.SchemaField("views", "INT64"),
    bigquery.SchemaField("minutes_watched", "FLOAT64"),
    bigquery.SchemaField("avg_view_duration_s", "FLOAT64"),
    bigquery.SchemaField("avg_view_pct", "FLOAT64"),
    bigquery.SchemaField("likes", "INT64"),
    bigquery.SchemaField("subscribers_gained", "INT64"),
    bigquery.SchemaField("loaded_at", "TIMESTAMP"),
]
CHANNEL_SCHEMA = [
    bigquery.SchemaField("day", "DATE"),
    bigquery.SchemaField("views", "INT64"),
    bigquery.SchemaField("minutes_watched", "FLOAT64"),
    bigquery.SchemaField("likes", "INT64"),
    bigquery.SchemaField("subscribers_gained", "INT64"),
    bigquery.SchemaField("subscribers_lost", "INT64"),
    bigquery.SchemaField("loaded_at", "TIMESTAMP"),
]
TRAFFIC_SCHEMA = [
    bigquery.SchemaField("snapshot_date", "DATE"),
    bigquery.SchemaField("video_id", "STRING"),
    bigquery.SchemaField("traffic_source", "STRING"),
    bigquery.SchemaField("views", "INT64"),
]


def kept_rows(bq: bigquery.Client, table: str, loaded: set[str]) -> list[dict]:
    """Rows already in the table for videos this run did not bring, so replacing the table does not erase them."""
    try:
        rows = bq.query(f"SELECT * FROM `{table}`").result()
    except NotFound:
        return []
    out = []
    for r in rows:
        if r["video_id"] not in loaded:
            d = dict(r)
            d["day"] = d["day"].isoformat()
            d["loaded_at"] = d["loaded_at"].isoformat() if d["loaded_at"] else None
            out.append(d)
    return out


def main() -> None:
    cfg = config.load()
    creds = auth.youtube_credentials()
    yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
    ya = build("youtubeAnalytics", "v2", credentials=creds, cache_discovery=False)
    bq = bqh.client(cfg)
    bqh.ensure_datasets(bq, cfg)

    end = dt.date.today() - dt.timedelta(days=1)
    start = end - dt.timedelta(days=cfg["analytics_lookback_days"])
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    ch = yt.channels().list(part="snippet,contentDetails", mine=True).execute()["items"][0]
    ids, _ = uploads.list_uploads(yt, ch["contentDetails"]["relatedPlaylists"]["uploads"], channel_id=ch["id"],
                                  known=lambda: bqh.known_video_ids(bq, cfg, ch["id"]))
    daily, traffic = [], []
    for vid in ids:
        r = ya.reports().query(
            ids="channel==MINE", startDate=start.isoformat(), endDate=end.isoformat(),
            metrics="views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,likes,subscribersGained",
            dimensions="day", filters=f"video=={vid}",
        ).execute()
        for day, v, mins, avd, avp, lk, subs in r.get("rows", []):
            daily.append({"day": day, "video_id": vid, "views": int(v), "minutes_watched": float(mins),
                          "avg_view_duration_s": float(avd), "avg_view_pct": float(avp),
                          "likes": int(lk), "subscribers_gained": int(subs), "loaded_at": now})
        t = ya.reports().query(
            ids="channel==MINE", startDate=start.isoformat(), endDate=end.isoformat(),
            metrics="views", dimensions="insightTrafficSourceType", filters=f"video=={vid}",
        ).execute()
        for src, v in t.get("rows", []):
            traffic.append({"snapshot_date": end.isoformat(), "video_id": vid,
                            "traffic_source": src, "views": int(v)})

    p, ds = cfg["gcp_project"], cfg["datasets"]["raw"]
    # The whole lookback window is re-pulled every run, so replace the table instead of appending.
    # A video that did not come this time keeps the rows it had.
    kept = kept_rows(bq, f"{p}.{ds}.video_daily", {r["video_id"] for r in daily})
    if kept:
        print(f"kept {len(kept)} earlier daily rows of {len({r['video_id'] for r in kept})} videos that did not come")
        daily += kept
    n1 = bqh.load_rows(bq, f"{p}.{ds}.video_daily", daily, DAILY_SCHEMA, partition_field="day", mode="truncate")
    n2 = bqh.load_rows(bq, f"{p}.{ds}.video_traffic", traffic, TRAFFIC_SCHEMA, partition_field="snapshot_date",
                     mode="partition", partition_day=end.isoformat())
    r = ya.reports().query(
        ids="channel==MINE", startDate=ch["snippet"]["publishedAt"][:10], endDate=end.isoformat(),
        metrics="views,estimatedMinutesWatched,likes,subscribersGained,subscribersLost", dimensions="day",
    ).execute()
    channel = [{"day": day, "views": int(v), "minutes_watched": float(mins), "likes": int(lk),
                "subscribers_gained": int(sg), "subscribers_lost": int(sl), "loaded_at": now}
               for day, v, mins, lk, sg, sl in r.get("rows", [])]
    n3 = bqh.load_rows(bq, f"{p}.{ds}.channel_daily", channel, CHANNEL_SCHEMA, partition_field="day", mode="truncate")
    print(f"loaded {n1} daily rows, {n2} traffic rows and {n3} channel days")


if __name__ == "__main__":
    main()
