-- Lacuna (own channel): which videos keep their views after launch?
-- Works for a young channel: compares average views per day in the first week with average views per day
-- from day `tail_from` on. Raise both numbers as the channel ages (e.g. 30 and 60).
DECLARE tail_from INT64 DEFAULT 14;  -- the "long tail" starts at this age, in days
DECLARE min_age  INT64 DEFAULT 21;   -- only videos at least this old

WITH meta AS (
  SELECT * EXCEPT(rn) FROM (
    SELECT video_id, title, is_short, DATE(published_at, 'America/Sao_Paulo') AS pub_day,
           ROW_NUMBER() OVER (PARTITION BY video_id ORDER BY snapshot_date DESC) rn
    FROM raw.video_snapshots WHERE is_own_channel)
  WHERE rn = 1
), bounds AS (SELECT MIN(day) AS first_day, MAX(day) AS last_day FROM raw.video_daily),
per_video AS (
  SELECT m.video_id,
         SUM(d.views) AS views_total,
         SUM(IF(DATE_DIFF(d.day, m.pub_day, DAY) BETWEEN 0 AND 6, d.views, 0)) AS views_week1,
         SUM(IF(DATE_DIFF(d.day, m.pub_day, DAY) >= tail_from, d.views, 0)) AS views_tail,
         SUM(IF(DATE_DIFF(d.day, m.pub_day, DAY) BETWEEN 14 AND 20, d.views, 0)) AS views_d14_20,
         -- weighted by views: a day with 14 views must not count as much as launch day
         SAFE_DIVIDE(SUM(d.avg_view_pct * d.views), SUM(d.views)) AS avg_view_pct
  FROM meta m JOIN raw.video_daily d USING (video_id)
  GROUP BY 1
), traffic AS (
  SELECT video_id,
         SAFE_DIVIDE(SUM(IF(traffic_source = 'YT_SEARCH', views, 0)), SUM(views)) AS search_share,
         SAFE_DIVIDE(SUM(IF(traffic_source = 'RELATED_VIDEO', views, 0)), SUM(views)) AS suggested_share,
         SAFE_DIVIDE(SUM(IF(traffic_source IN ('SHORTS', 'BROWSE', 'SUBSCRIBER'), views, 0)), SUM(views)) AS feed_share
  FROM raw.video_traffic
  WHERE snapshot_date = (SELECT MAX(snapshot_date) FROM raw.video_traffic)
  GROUP BY 1
)
SELECT m.title, m.is_short, m.pub_day,
       DATE_DIFF(b.last_day, m.pub_day, DAY) AS age_days,
       p.views_total, p.views_week1,
       ROUND(p.views_week1 / 7, 1) AS per_day_week1,
       ROUND(SAFE_DIVIDE(p.views_tail, DATE_DIFF(b.last_day, m.pub_day, DAY) - tail_from + 1), 1) AS per_day_tail,
       -- share of the launch pace the video still keeps (1.0 = as strong as week 1)
       ROUND(SAFE_DIVIDE(SAFE_DIVIDE(p.views_tail, DATE_DIFF(b.last_day, m.pub_day, DAY) - tail_from + 1),
                         p.views_week1 / 7), 3) AS keeps_pace,
       -- same-age comparison: average views per day in days 14-20 (fair across videos of different ages)
       ROUND(p.views_d14_20 / 7, 1) AS per_day_d14_20,
       ROUND(p.avg_view_pct, 1) AS avg_view_pct,
       ROUND(t.search_share, 3) AS search_share, ROUND(t.suggested_share, 3) AS suggested_share,
       ROUND(t.feed_share, 3) AS feed_share
FROM meta m JOIN per_video p USING (video_id) CROSS JOIN bounds b
LEFT JOIN traffic t USING (video_id)
WHERE m.pub_day >= b.first_day                              -- whole first week is inside the loaded data
  AND DATE_DIFF(b.last_day, m.pub_day, DAY) >= min_age
ORDER BY per_day_d14_20 DESC;
