"""Offline tests with fake data; no API calls. Run: python -m unittest discover -s tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lacuna_bq import retention  # noqa: E402


def fake_rows():
    """A 20 s Short: hook drop at the start, a cliff at 50% (10 s), a loop bump near the end."""
    rows = []
    for i in range(1, 101):
        r = i / 100
        if r <= 0.01:
            w = 1.10
        elif r <= 0.03:
            w = 0.80                      # hook: 1.10 -> 0.80 at 0.02
        elif r < 0.50:
            w = 0.80 - (r - 0.03) * 0.2   # slow decline
        else:
            w = 0.45 - (r - 0.50) * 0.1   # cliff at 0.50
        if r >= 0.98:
            w += 0.05                     # rewatch bump
        rows.append([r, round(w, 4), 0.5])
    return rows


class ParseRows(unittest.TestCase):
    def test_sorts_and_reads_optional_relative(self):
        pts = retention.parse_rows([[0.02, 0.9], [0.01, 1.0, 0.7]])
        self.assertEqual([p.ratio for p in pts], [0.01, 0.02])
        self.assertEqual(pts[0].relative, 0.7)
        self.assertIsNone(pts[1].relative)

    def test_empty(self):
        self.assertEqual(retention.parse_rows([]), [])
        self.assertEqual(retention.parse_rows(None), [])


class Seconds(unittest.TestCase):
    def test_ratio_to_seconds(self):
        self.assertEqual(retention.ratio_to_seconds(0.5, 20), 10.0)
        self.assertEqual(retention.ratio_to_seconds(0.37, 61), 22.57)


class FindDrops(unittest.TestCase):
    def setUp(self):
        self.pts = retention.parse_rows(fake_rows())

    def test_biggest_drops_first_in_seconds(self):
        drops = retention.find_drops(self.pts, duration_s=20, top_n=2)
        self.assertEqual(len(drops), 2)
        hook, cliff = drops               # hook falls 0.30, cliff about 0.26
        self.assertEqual((hook.rank, cliff.rank), (1, 2))
        self.assertEqual((cliff.from_ratio, cliff.to_ratio), (0.49, 0.5))
        self.assertEqual((cliff.from_s, cliff.to_s), (9.8, 10.0))
        self.assertEqual((hook.from_ratio, hook.to_ratio), (0.01, 0.02))
        self.assertAlmostEqual(hook.drop_abs, 0.30, places=4)
        self.assertAlmostEqual(hook.drop_rel, 0.30 / 1.10, places=4)

    def test_rises_are_never_drops(self):
        drops = retention.find_drops(self.pts, duration_s=20, top_n=100)
        self.assertTrue(all(d.drop_abs > 0 for d in drops))
        self.assertNotIn(0.98, [d.to_ratio for d in drops])

    def test_min_gap_keeps_drops_apart(self):
        pts = retention.parse_rows([[0.01, 1.0], [0.02, 0.8], [0.03, 0.6], [0.04, 0.59], [0.05, 0.3]])
        drops = retention.find_drops(pts, duration_s=10, top_n=3, min_gap=2)
        idx = sorted(round(d.to_ratio * 100) for d in drops)
        self.assertTrue(all(b - a >= 2 for a, b in zip(idx, idx[1:])))
        self.assertEqual(drops[0].to_ratio, 0.05)

    def test_flat_curve_has_no_drops(self):
        pts = retention.parse_rows([[i / 100, 0.5] for i in range(1, 101)])
        self.assertEqual(retention.find_drops(pts, duration_s=30), [])


class Rows(unittest.TestCase):
    def test_curve_and_drop_rows(self):
        pts = retention.parse_rows(fake_rows())
        curve = retention.curve_rows("abc", pts, 20, "2026-12-12", "2026-12-12T00:00:00+00:00")
        self.assertEqual(len(curve), 100)
        self.assertEqual(curve[49]["elapsed_s"], 10.0)
        self.assertEqual(curve[0]["video_id"], "abc")
        drops = retention.drop_rows("abc", retention.find_drops(pts, 20, top_n=1), "2026-12-12")
        self.assertEqual(drops[0]["rank"], 1)
        self.assertEqual(drops[0]["snapshot_date"], "2026-12-12")
        self.assertIn("drop_rel", drops[0])


if __name__ == "__main__":
    unittest.main()
