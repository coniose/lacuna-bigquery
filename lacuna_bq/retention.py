"""Pure helpers for the audience retention curve (no Google imports, so tests run offline).

The YouTube Analytics `audienceRetention` report returns one row per point of the video,
`elapsedVideoTimeRatio` from 0.01 to 1.0 (100 points), with:
  - audienceWatchRatio: share of the audience still watching at that point. It can go above 1
    when people rewatch or loop a part (common in Shorts).
  - relativeRetentionPerformance: 0..1, how this point compares with videos of similar length
    on YouTube (0.5 = typical).

A drop is the fall in audienceWatchRatio between two consecutive points. Drops only show
where people left (correlation). Why they left needs a test: re-edit that stretch and repost.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Point:
    ratio: float                     # elapsedVideoTimeRatio, 0..1
    watch_ratio: float               # audienceWatchRatio
    relative: float | None = None    # relativeRetentionPerformance (may be missing)


@dataclass(frozen=True)
class Drop:
    rank: int
    from_ratio: float
    to_ratio: float
    from_s: float
    to_s: float
    watch_before: float
    watch_after: float
    drop_abs: float                  # watch_before - watch_after
    drop_rel: float                  # drop_abs / watch_before (share of the remaining audience lost)


def parse_rows(rows: list[list]) -> list[Point]:
    """API rows -> points sorted by ratio. Accepts [ratio, watch] or [ratio, watch, relative]."""
    pts = []
    for r in rows or []:
        rel = float(r[2]) if len(r) > 2 and r[2] is not None else None
        pts.append(Point(float(r[0]), float(r[1]), rel))
    return sorted(pts, key=lambda p: p.ratio)


def ratio_to_seconds(ratio: float, duration_s: int | float) -> float:
    return round(float(ratio) * float(duration_s), 2)


def find_drops(points: list[Point], duration_s: int | float, top_n: int = 5,
               min_gap: int = 2, min_drop: float = 0.0) -> list[Drop]:
    """Strongest falls between consecutive points, biggest first.

    min_gap: two drops must be at least this many points apart, so one long fall is not
    reported as five neighbours. The first step (start of the video) is included: in Shorts it
    is the hook, often the biggest drop of all.
    """
    pts = sorted(points, key=lambda p: p.ratio)
    steps = []
    for i in range(1, len(pts)):
        a, b = pts[i - 1], pts[i]
        d = a.watch_ratio - b.watch_ratio
        if d > min_drop:
            steps.append((d, i))
    steps.sort(key=lambda s: (-s[0], s[1]))

    chosen: list[int] = []
    for _, i in steps:
        if all(abs(i - j) >= min_gap for j in chosen):
            chosen.append(i)
        if len(chosen) >= top_n:
            break

    out = []
    for rank, i in enumerate(chosen, start=1):
        a, b = pts[i - 1], pts[i]
        d = a.watch_ratio - b.watch_ratio
        out.append(Drop(
            rank=rank,
            from_ratio=a.ratio, to_ratio=b.ratio,
            from_s=ratio_to_seconds(a.ratio, duration_s), to_s=ratio_to_seconds(b.ratio, duration_s),
            watch_before=a.watch_ratio, watch_after=b.watch_ratio,
            drop_abs=round(d, 6),
            drop_rel=round(d / a.watch_ratio, 6) if a.watch_ratio > 0 else 0.0,
        ))
    return out


def curve_rows(video_id: str, points: list[Point], duration_s: int | float,
               snapshot: str, loaded_at: str) -> list[dict]:
    """Rows for raw.video_retention."""
    return [{
        "snapshot_date": snapshot, "video_id": video_id, "duration_s": int(duration_s),
        "elapsed_ratio": p.ratio, "elapsed_s": ratio_to_seconds(p.ratio, duration_s),
        "audience_watch_ratio": p.watch_ratio, "relative_retention_performance": p.relative,
        "loaded_at": loaded_at,
    } for p in points]


def drop_rows(video_id: str, drops: list[Drop], snapshot: str) -> list[dict]:
    """Rows for features.retention_drops."""
    return [{"snapshot_date": snapshot, "video_id": video_id, **d.__dict__} for d in drops]
