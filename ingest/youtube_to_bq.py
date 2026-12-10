"""Daily snapshot of video stats (own channel + benchmark channels) into BigQuery raw.video_snapshots."""
from __future__ import annotations

import datetime as dt
import re
import sys
from pathlib import Path
from typing import Iterator

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from google.cloud import bigquery  # noqa: E402
from googleapiclient.discovery import build  # noqa: E402

from lacuna_bq import auth, bq as bqh, config  # noqa: E402

SCHEMA = [
    bigquery.SchemaField("snapshot_date", "DATE"),
    bigquery.SchemaField("channel_id", "STRING"),
    bigquery.SchemaField("channel_title", "STRING"),
    bigquery.SchemaField("is_own_channel", "BOOL"),
    bigquery.SchemaField("video_id", "STRING"),
    bigquery.SchemaField("published_at", "TIMESTAMP"),
    bigquery.SchemaField("title", "STRING"),
    bigquery.SchemaField("description", "STRING"),
    bigquery.SchemaField("tags", "STRING", mode="REPEATED"),
    bigquery.SchemaField("duration_s", "INT64"),
    bigquery.SchemaField("is_short", "BOOL"),
    bigquery.SchemaField("views", "INT64"),
    bigquery.SchemaField("likes", "INT64"),
    bigquery.SchemaField("comments", "INT64"),
]


def iso_duration_seconds(s: str) -> int:
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", s or "")
    if not m:
        return 0
    d, h, mi, se = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + se


def channels(yt, cfg: dict) -> list[tuple[str, str, str, bool]]:
    """(channel_id, title, uploads_playlist, is_own)."""
    out = []
    mine = yt.channels().list(part="snippet,contentDetails", mine=True).execute()
    for c in mine.get("items", []):
        out.append((c["id"], c["snippet"]["title"], c["contentDetails"]["relatedPlaylists"]["uploads"], True))
    for handle in cfg.get("benchmark_handles", []):
        r = yt.channels().list(part="snippet,contentDetails", forHandle=handle).execute()
        if not r.get("items"):
            print(f"warning: handle not found, skipped: {handle}")
            continue
        c = r["items"][0]
        out.append((c["id"], c["snippet"]["title"], c["contentDetails"]["relatedPlaylists"]["uploads"], False))
    return out


def video_ids(yt, playlist_id: str, limit: int) -> Iterator[str]:
    token, n = None, 0
    while True:
        r = yt.playlistItems().list(part="contentDetails", playlistId=playlist_id,
                                    maxResults=50, pageToken=token).execute()
        for it in r["items"]:
            yield it["contentDetails"]["videoId"]
            n += 1
            if n >= limit:
                return
        token = r.get("nextPageToken")
        if not token:
            return


def video_rows(yt, ch: tuple, ids: list[str], snapshot: str) -> Iterator[dict]:
    channel_id, channel_title, _, is_own = ch
    for i in range(0, len(ids), 50):
        r = yt.videos().list(part="snippet,statistics,contentDetails", id=",".join(ids[i:i + 50])).execute()
        for v in r["items"]:
            sn, st, cd = v["snippet"], v.get("statistics", {}), v["contentDetails"]
            secs = iso_duration_seconds(cd.get("duration", ""))
            yield {
                "snapshot_date": snapshot,
                "channel_id": channel_id,
                "channel_title": channel_title,
                "is_own_channel": is_own,
                "video_id": v["id"],
                "published_at": sn["publishedAt"],
                "title": sn["title"],
                "description": sn.get("description", "")[:5000],
                "tags": sn.get("tags", []),
                "duration_s": secs,
                "is_short": secs <= 180,
                "views": int(st.get("viewCount", 0)),
                "likes": int(st.get("likeCount", 0)),
                "comments": int(st.get("commentCount", 0)),
            }


def main() -> None:
    cfg = config.load()
    yt = build("youtube", "v3", credentials=auth.youtube_credentials(), cache_discovery=False)
    bq = bqh.client(cfg)
    bqh.ensure_datasets(bq, cfg)
    snapshot = dt.date.today().isoformat()
    rows: list[dict] = []
    for ch in channels(yt, cfg):
        ids = list(video_ids(yt, ch[2], cfg["max_videos_per_channel"]))
        rows.extend(video_rows(yt, ch, ids, snapshot))
        print(f"{ch[1]}: {len(ids)} videos")
    table = f"{cfg['gcp_project']}.{cfg['datasets']['raw']}.video_snapshots"
    n = bqh.load_rows(bq, table, rows, SCHEMA, partition_field="snapshot_date",
                      mode="partition", partition_day=snapshot)
    print(f"loaded {n} rows into {table}")


if __name__ == "__main__":
    main()
