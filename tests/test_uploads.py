import contextlib
import io
import unittest

from lacuna_bq import uploads


class Call:
    def __init__(self, value):
        self.value = value

    def execute(self):
        return self.value


class FakeYouTube:
    """`lists` maps a page size to the list YouTube would return with it."""

    def __init__(self, lists, total, alive=()):
        self.lists, self.total, self.alive, self.reads = lists, total, alive, []

    def playlistItems(self):
        return self

    def videos(self):
        return FakeVideos(self.alive)

    def list(self, part, playlistId, maxResults, pageToken=None):
        if pageToken is None:
            self.reads.append(maxResults)
        ids, start = self.lists.get(maxResults, self.lists[50]), int(pageToken or 0)
        r = {"items": [{"contentDetails": {"videoId": v}} for v in ids[start:start + maxResults]],
             "pageInfo": {"totalResults": self.total}}
        if start + maxResults < len(ids):
            r["nextPageToken"] = str(start + maxResults)
        return Call(r)


class FakeVideos:
    def __init__(self, alive):
        self.alive = alive

    def list(self, part, id):
        return Call({"items": [{"id": v, "snippet": {"channelId": c}} for v, c in self.alive if v in id.split(",")]})


ALL = [f"v{i}" for i in range(73)]
BROKEN = ALL[:50] + ["v0", "v1"] + ALL[52:]  # repeats two at the page break, loses v50 and v51


def run(yt, **kw):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        return uploads.list_uploads(yt, "UU", **kw), out.getvalue()


class UploadList(unittest.TestCase):
    def test_a_complete_list_is_read_once(self):
        yt = FakeYouTube({50: ALL}, 73)
        self.assertEqual(run(yt)[0], (ALL, 0))
        self.assertEqual(yt.reads, [50])

    def test_rereading_recovers_what_a_page_break_lost(self):
        yt = FakeYouTube({50: BROKEN, 40: ALL}, 73)
        (ids, missing), _ = run(yt)
        self.assertEqual((sorted(ids), missing, yt.reads), (sorted(ALL), 0, [50, 40]))

    def test_known_videos_are_the_last_step_and_deleted_or_foreign_ones_stay_out(self):
        yt = FakeYouTube({50: BROKEN}, 73, alive=[("v50", "me"), ("v51", "me"), ("other", "them")])
        (ids, missing), _ = run(yt, channel_id="me", known=lambda: ["v3", "v50", "v51", "other", "deleted"])
        self.assertEqual((sorted(ids), missing), (sorted(ALL), 0))

    def test_what_is_still_missing_is_reported(self):
        (ids, missing), text = run(FakeYouTube({50: BROKEN}, 73))
        self.assertEqual((len(ids), len(set(ids)), missing), (71, 71, 2))
        self.assertIn("WARNING", text)

    def test_the_limit_counts_different_videos(self):
        yt = FakeYouTube({50: [f"v{i}" for i in range(400)]}, 400)
        (ids, missing), _ = run(yt, limit=300)
        self.assertEqual((len(ids), missing, yt.reads), (300, 0, [50]))


if __name__ == "__main__":
    unittest.main()
