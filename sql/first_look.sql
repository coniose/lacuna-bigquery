-- First question: what separates Lacuna's breakout Shorts from the long videos?
-- Uses the latest snapshot per video.
WITH latest AS (
  SELECT * EXCEPT(rn) FROM (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY video_id ORDER BY snapshot_date DESC) rn
    FROM raw.video_snapshots WHERE is_own_channel)
  WHERE rn = 1
), traffic AS (
  SELECT video_id,
         SAFE_DIVIDE(SUM(IF(traffic_source = 'YT_SEARCH', views, 0)), SUM(views)) AS search_share,
         SAFE_DIVIDE(SUM(IF(traffic_source IN ('SHORTS', 'SUBSCRIBER', 'BROWSE'), views, 0)), SUM(views)) AS feed_share
  FROM raw.video_traffic
  WHERE snapshot_date = (SELECT MAX(snapshot_date) FROM raw.video_traffic)
  GROUP BY 1
), watch AS (
  -- weighted by views: a day with 14 views must not count as much as launch day
  SELECT video_id, SAFE_DIVIDE(SUM(avg_view_pct * views), SUM(views)) AS avg_view_pct
  FROM raw.video_daily GROUP BY 1
)
SELECT l.is_short, COUNT(*) AS videos,
       APPROX_QUANTILES(l.views, 2)[OFFSET(1)] AS median_views, MAX(l.views) AS max_views,
       ROUND(AVG(w.avg_view_pct), 1) AS avg_view_pct,
       ROUND(AVG(t.search_share), 3) AS search_share, ROUND(AVG(t.feed_share), 3) AS feed_share
FROM latest l LEFT JOIN traffic t USING (video_id) LEFT JOIN watch w USING (video_id)
GROUP BY 1 ORDER BY 1 DESC;
