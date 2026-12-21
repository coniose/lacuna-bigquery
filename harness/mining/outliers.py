"""Which videos did far better than usual for the channel that made them?

    python harness/mining/outliers.py direction/channels.txt --top 20

`channels.txt` has one YouTube handle per line, such as @somechannel; lines starting with # are ignored.
The key comes from the YOUTUBE_API_KEY environment variable and is never printed.

Score = views / median views of the same channel's other videos in the same format. A score of 6 means
six times what that channel usually gets, so a small channel and a giant can share one list.
"""
import argparse
import datetime as dt
import http.client
import json
import os
import pathlib
import re
import statistics
import sys
import urllib.parse
import urllib.request

API = "https://www.googleapis.com/youtube/v3/"
SHORT_LIMIT = 180  # seconds. The API does not say which videos are Shorts, so length stands in for it.


def seconds(iso):
    """'PT1M5S' to 65."""
    match = re.fullmatch(r"P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?", iso or "")
    if not match:
        return 0
    days, hours, minutes, secs = (int(x or 0) for x in match.groups())
    return ((days * 24 + hours) * 60 + minutes) * 60 + secs


def score(videos, today, min_age_days=7, min_peers=5):
    """Adds `format`, `usual` and `score` to each video and returns the best first.

    Videos younger than `min_age_days` are left out, because they are still collecting views. So are
    videos with fewer than `min_peers` others to be compared with.
    """
    groups = {}
    for video in videos:
        if (today - video["published"]).days >= min_age_days and video["seconds"] > 0:
            kind = "short" if video["seconds"] <= SHORT_LIMIT else "long"
            groups.setdefault((video["channel"], kind), []).append(video)
    scored = []
    for (_, kind), group in groups.items():
        for i, video in enumerate(group):
            peers = [other["views"] for j, other in enumerate(group) if j != i]
            if len(peers) < min_peers:
                continue
            usual = statistics.median(peers)
            if usual > 0:
                scored.append({**video, "format": kind, "usual": usual, "score": video["views"] / usual})
    return sorted(scored, key=lambda v: -v["score"])


def call(resource, key, **query):
    # The key travels in a header, so it does not end up in an address or an error message.
    request = urllib.request.Request(API + resource + "?" + urllib.parse.urlencode(query), headers={"X-Goog-Api-Key": key})
    with urllib.request.urlopen(request, timeout=30) as answer:
        return json.load(answer)


def channel_videos(handle, key, limit):
    found = call("channels", key, part="contentDetails", forHandle=handle).get("items")
    if not found:
        raise LookupError(f"channel not found: {handle}")
    uploads, ids, page = found[0]["contentDetails"]["relatedPlaylists"]["uploads"], [], {}
    while len(ids) < limit:
        answer = call("playlistItems", key, part="contentDetails", playlistId=uploads, maxResults=50, **page)
        ids += [item["contentDetails"]["videoId"] for item in answer.get("items", [])]
        if "nextPageToken" not in answer:
            break
        page = {"pageToken": answer["nextPageToken"]}
    videos = []
    for start in range(0, min(len(ids), limit), 50):
        batch = ",".join(ids[start:min(start + 50, limit)])
        for item in call("videos", key, part="snippet,statistics,contentDetails", id=batch).get("items", []):
            videos.append({
                "channel": handle, "id": item["id"], "title": item["snippet"]["title"],
                "views": int(item["statistics"].get("viewCount", 0)),
                "seconds": seconds(item["contentDetails"].get("duration")),
                "published": dt.datetime.fromisoformat(item["snippet"]["publishedAt"].replace("Z", "+00:00")).date()})
    return videos


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("channels", type=pathlib.Path)
    parser.add_argument("--top", type=int, default=20)
    parser.add_argument("--per-channel", type=int, default=100, help="how many recent uploads to read")
    parser.add_argument("--min-age", type=int, default=7, help="days a video needs before it counts")
    options = parser.parse_args()
    key = os.environ.get("YOUTUBE_API_KEY", "").strip()
    if not key:
        return "Set the YOUTUBE_API_KEY environment variable first."
    if not re.fullmatch(r"[\w-]+", key):
        return "YOUTUBE_API_KEY has characters that no key has. Copy it again."
    if not options.channels.is_file():
        return f"No such file: {options.channels}. Write one handle per line, such as @somechannel."
    lines = (line.strip() for line in options.channels.read_text(encoding="utf-8-sig").splitlines())
    handles = {line.lower(): line for line in lines if line and not line.startswith("#")}.values()
    videos, failed = [], []
    for handle in handles:
        try:
            videos += channel_videos(handle, key, options.per_channel)
        except (LookupError, OSError, ValueError, http.client.HTTPException) as error:  # one bad channel does not stop the others
            failed.append(f"{handle}: {error}")
    for video in score(videos, dt.datetime.now(dt.timezone.utc).date(), options.min_age)[:options.top]:
        print(f"{video['score']:6.1f}x  {video['format']:5}  {video['views']:>11,}  {video['channel']}  "
              f"{video['title']}  https://youtu.be/{video['id']}")
    if failed:
        print("Not read:", *failed, sep="\n  ", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
