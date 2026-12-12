"""Audience retention curve per own video (YouTube Analytics `audienceRetention` report).

Tables:
  raw.video_retention         100 points per video: elapsed ratio and seconds, audienceWatchRatio,
                              relativeRetentionPerformance
  features.retention_drops    the strongest falls of each curve, in seconds (top N per video)

Study first, routine later: this runs on the owner's machine (Skynet) with the same OAuth token as
the other loaders (token.json, scope yt-analytics.readonly). It is not part of job.py / Railway.

Usage:
  python ingest/retention_to_bq.py                      # all own videos -> BigQuery
  python ingest/retention_to_bq.py --video ID --video ID2
  python ingest/retention_to_bq.py --limit 10 --no-bq --out out/retencao   # CSV only, no BigQuery
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lacuna_bq import auth, config, retention  # noqa: E402

CURVE_FIELDS = [
    ("snapshot_date", "DATE"), ("video_id", "STRING"), ("duration_s", "INT64"),
    ("elapsed_ratio", "FLOAT64"), ("elapsed_s", "FLOAT64"),
    ("audience_watch_ratio", "FLOAT64"), ("relative_retention_performance", "FLOAT64"),
    ("loaded_at", "TIMESTAMP"),
]
DROP_FIELDS = [
    ("snapshot_date", "DATE"), ("video_id", "STRING"), ("rank", "INT64"),
    ("from_ratio", "FLOAT64"), ("to_ratio", "FLOAT64"), ("from_s", "FLOAT64"), ("to_s", "FLOAT64"),
    ("watch_before", "FLOAT64"), ("watch_after", "FLOAT64"),
    ("drop_abs", "FLOAT64"), ("drop_rel", "FLOAT64"),
]


def own_videos(yt) -> list[tuple[str, str]]:
    """(video_id, published date YYYY-MM-DD) for every upload of the logged-in channel."""
    ch = yt.channels().list(part="contentDetails", mine=True).execute()["items"][0]
    pl = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    out, token = [], None
    while True:
        r = yt.playlistItems().list(part="contentDetails", playlistId=pl, maxResults=50, pageToken=token).execute()
        for it in r["items"]:
            cd = it["contentDetails"]
            out.append((cd["videoId"], cd.get("videoPublishedAt", "2020-01-01")[:10]))
        token = r.get("nextPageToken")
        if not token:
            return out


def video_meta(yt, ids: list[str]) -> dict[str, tuple[int, str]]:
    """video_id -> (duration_s, published date) from the Data API."""
    from ingest.youtube_to_bq import iso_duration_seconds
    meta = {}
    for i in range(0, len(ids), 50):
        r = yt.videos().list(part="contentDetails,snippet", id=",".join(ids[i:i + 50])).execute()
        for v in r["items"]:
            meta[v["id"]] = (iso_duration_seconds(v["contentDetails"].get("duration", "")),
                             v["snippet"]["publishedAt"][:10])
    return meta


def retention_points(ya, video_id: str, start: str, end: str, audience: str | None) -> list[retention.Point]:
    filters = f"video=={video_id}"
    if audience:
        filters += f";audienceType=={audience}"
    r = ya.reports().query(
        ids="channel==MINE", startDate=start, endDate=end,
        metrics="audienceWatchRatio,relativeRetentionPerformance",
        dimensions="elapsedVideoTimeRatio", filters=filters,
    ).execute()
    return retention.parse_rows(r.get("rows", []))


def write_csv(path: Path, rows: list[dict], fields: list[tuple[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=[n for n, _ in fields], extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--video", action="append", default=[], help="video id (repeatable); default: all own videos")
    ap.add_argument("--limit", type=int, default=0, help="only the N most recent videos")
    ap.add_argument("--top", type=int, default=5, help="drops kept per video")
    ap.add_argument("--audience", choices=["ORGANIC", "AD_INSTREAM", "AD_INDISPLAY"],
                    help="filter by audience type (default: all viewers)")
    ap.add_argument("--out", type=Path, help="also write CSVs to this folder (e.g. out/retencao)")
    ap.add_argument("--no-bq", action="store_true", help="skip BigQuery (use with --out)")
    args = ap.parse_args(argv)

    from googleapiclient.discovery import build

    cfg = config.load()
    creds = auth.youtube_credentials()
    yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
    ya = build("youtubeAnalytics", "v2", credentials=creds, cache_discovery=False)

    ids = args.video or [vid for vid, _ in own_videos(yt)]
    if args.limit:
        ids = ids[:args.limit]
    meta = video_meta(yt, ids)

    end = (dt.date.today() - dt.timedelta(days=1)).isoformat()
    snapshot = dt.date.today().isoformat()
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    curves, drops = [], []
    for vid in ids:
        if vid not in meta:
            print(f"warning: video not found, skipped: {vid}")
            continue
        duration, published = meta[vid]
        if published > end:  # published today: no complete day yet, the API rejects start > end (412)
            print(f"{vid}: published {published}, no complete day yet")
            continue
        pts = retention_points(ya, vid, published, end, args.audience)
        if not pts:
            print(f"{vid}: no retention data yet (too few views or too new)")
            continue
        found = retention.find_drops(pts, duration, top_n=args.top)
        curves += retention.curve_rows(vid, pts, duration, snapshot, now)
        drops += retention.drop_rows(vid, found, snapshot)
        worst = found[0] if found else None
        print(f"{vid}: {len(pts)} points, {duration}s"
              + (f", biggest drop {worst.from_s:.1f}s->{worst.to_s:.1f}s (-{worst.drop_rel:.0%})" if worst else ""))

    if args.out:
        write_csv(args.out / "video_retention.csv", curves, CURVE_FIELDS)
        write_csv(args.out / "retention_drops.csv", drops, DROP_FIELDS)
        print(f"CSVs written to {args.out}")
    if args.no_bq:
        return

    from google.cloud import bigquery

    from lacuna_bq import bq as bqh

    def schema(fields):
        return [bigquery.SchemaField(n, t) for n, t in fields]

    bq = bqh.client(cfg)
    bqh.ensure_datasets(bq, cfg)
    p, ds = cfg["gcp_project"], cfg["datasets"]
    # A full run replaces today's partition (re-running does not duplicate rows). A partial run
    # (--video / --limit) appends, so it does not wipe the other videos loaded today.
    mode = "append" if (args.video or args.limit) else "partition"
    n1 = bqh.load_rows(bq, f"{p}.{ds['raw']}.video_retention", curves, schema(CURVE_FIELDS),
                       partition_field="snapshot_date", mode=mode, partition_day=snapshot)
    n2 = bqh.load_rows(bq, f"{p}.{ds['features']}.retention_drops", drops, schema(DROP_FIELDS),
                       partition_field="snapshot_date", mode=mode, partition_day=snapshot)
    print(f"loaded {n1} curve rows and {n2} drop rows")


if __name__ == "__main__":
    main()
