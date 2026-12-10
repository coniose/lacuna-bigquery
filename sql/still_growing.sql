-- All channels (Lacuna + benchmarks): which OLD videos are still gaining views?
-- Needs daily runs of ingest/youtube_to_bq.py; meaningful after about 14 days of snapshots.
WITH s AS (
  SELECT video_id, channel_title, is_own_channel, title, is_short, published_at, snapshot_date, views
  FROM raw.video_snapshots
), span AS (
  SELECT video_id, MIN(snapshot_date) AS d0, MAX(snapshot_date) AS d1 FROM s GROUP BY 1
  HAVING DATE_DIFF(MAX(snapshot_date), MIN(snapshot_date), DAY) >= 7
)
SELECT a.channel_title, a.is_own_channel, a.title, a.is_short,
       DATE_DIFF(sp.d1, DATE(a.published_at), DAY) AS age_days,
       b.views AS views_now,
       ROUND(SAFE_DIVIDE(b.views - a.views, DATE_DIFF(sp.d1, sp.d0, DAY)), 1) AS views_per_day,
       ROUND(SAFE_DIVIDE(SAFE_DIVIDE(b.views - a.views, DATE_DIFF(sp.d1, sp.d0, DAY)), b.views) * 1000, 2) AS daily_gain_per_1000
FROM span sp
JOIN s a ON a.video_id = sp.video_id AND a.snapshot_date = sp.d0
JOIN s b ON b.video_id = sp.video_id AND b.snapshot_date = sp.d1
WHERE DATE_DIFF(sp.d1, DATE(a.published_at), DAY) >= 90
ORDER BY views_per_day DESC;
