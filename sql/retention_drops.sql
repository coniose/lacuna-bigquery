-- Strongest retention drops per Lacuna video, with title, from the latest retention run.
-- Each row is a second range to open in the editor: what was on screen and what was said there.
-- Correlation only: confirm a cause by re-editing that stretch and reposting (TikTok / Instagram).
WITH last_run AS (SELECT MAX(snapshot_date) AS d FROM features.retention_drops),
titles AS (
  SELECT video_id, ANY_VALUE(title) AS title, ANY_VALUE(is_short) AS is_short
  FROM raw.video_snapshots
  WHERE is_own_channel AND snapshot_date = (SELECT MAX(snapshot_date) FROM raw.video_snapshots)
  GROUP BY video_id
)
SELECT t.title, t.is_short, d.video_id, d.rank,
       ROUND(d.from_s, 1) AS from_s, ROUND(d.to_s, 1) AS to_s,
       ROUND(d.drop_rel * 100, 1) AS pct_of_audience_lost,
       ROUND(d.watch_before, 3) AS watch_before, ROUND(d.watch_after, 3) AS watch_after
FROM features.retention_drops d
JOIN last_run ON d.snapshot_date = last_run.d
LEFT JOIN titles t USING (video_id)
ORDER BY d.drop_rel DESC;
