"""The complete list of a channel's uploads.

playlistItems.list can repeat a video at a page break and leave another one out: the number of items
matches the declared total, the number of different videos does not. Which video disappears changes from
day to day and with the page size, so this module counts different videos, reads the list again with
other page sizes, and as a last step asks for videos seen in earlier loads by id.
"""
from __future__ import annotations

from typing import Callable, Iterable

PAGE_SIZES = (50, 40, 30, 20)


def _read(yt, playlist_id: str, page_size: int, limit: int | None) -> tuple[list[str], int]:
    """(video ids as listed, total declared by YouTube)."""
    ids, token, total = [], None, 0
    while True:
        r = yt.playlistItems().list(part="contentDetails", playlistId=playlist_id,
                                    maxResults=page_size, pageToken=token).execute()
        total = r.get("pageInfo", {}).get("totalResults", 0)
        ids += [it["contentDetails"]["videoId"] for it in r.get("items", [])]
        token = r.get("nextPageToken")
        if not token or (limit and len(ids) >= limit):
            return (ids[:limit] if limit else ids), total


def _still_exist(yt, channel_id: str, ids: list[str]) -> list[str]:
    out = []
    for i in range(0, len(ids), 50):
        r = yt.videos().list(part="snippet", id=",".join(ids[i:i + 50])).execute()
        out += [v["id"] for v in r.get("items", []) if v["snippet"]["channelId"] == channel_id]
    return out


def list_uploads(yt, playlist_id: str, limit: int | None = None, channel_id: str | None = None,
                 known: Callable[[], Iterable[str]] | None = None) -> tuple[list[str], int]:
    """(different video ids, how many are still missing). `known` is only called if rereading is not enough."""
    found: dict[str, None] = {}  # a dict keeps the order
    expected = 0
    for n, size in enumerate(PAGE_SIZES):
        ids, total = _read(yt, playlist_id, size, limit)
        found.update(dict.fromkeys(ids))
        expected = min(total, limit) if limit else total
        if len(found) >= expected:
            if n:
                print(f"upload list: complete after {n + 1} readings ({len(found)} videos)")
            return list(found), 0
    if known and channel_id:
        extra = [v for v in dict.fromkeys(known()) if v not in found]
        found.update(dict.fromkeys(_still_exist(yt, channel_id, extra)))
    missing = max(0, expected - len(found))
    if missing:
        print(f"WARNING: upload list incomplete: YouTube declares {expected}, found {len(found)}")
    return list(found), missing
