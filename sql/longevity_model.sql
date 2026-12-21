-- Long-term model: what makes an OLD video (90+ days) keep gaining views?
-- Label: daily gain over the last 14+ days of snapshots is in the top 25% for its channel and format.
-- Run only after still_growing.sql has at least ~14 days of snapshots; before that the label is noise.
CREATE OR REPLACE TABLE features.longevity_labeled AS
WITH s AS (SELECT video_id, snapshot_date, views FROM raw.video_snapshots),
span AS (
  SELECT video_id, MIN(snapshot_date) d0, MAX(snapshot_date) d1 FROM s GROUP BY 1
  HAVING DATE_DIFF(MAX(snapshot_date), MIN(snapshot_date), DAY) >= 14
), gain AS (
  SELECT sp.video_id, SAFE_DIVIDE(b.views - a.views, DATE_DIFF(sp.d1, sp.d0, DAY)) AS views_per_day
  FROM span sp
  JOIN s a ON a.video_id = sp.video_id AND a.snapshot_date = sp.d0
  JOIN s b ON b.video_id = sp.video_id AND b.snapshot_date = sp.d1
), latest AS (
  SELECT * FROM raw.video_snapshots WHERE TRUE
  QUALIFY ROW_NUMBER() OVER (PARTITION BY video_id ORDER BY snapshot_date DESC) = 1
), feats AS (  -- add features of your own here, such as the topic of each title
  SELECT video_id, channel_id, is_own_channel, published_at, is_short, title,
    CASE WHEN duration_s <= 30 THEN '<=30s' WHEN duration_s <= 60 THEN '31-60s'
         WHEN duration_s <= 180 THEN '61-180s' WHEN duration_s <= 600 THEN '3-10min' ELSE '>10min' END AS duration_bucket,
    EXTRACT(HOUR FROM published_at AT TIME ZONE 'America/Sao_Paulo') AS publish_hour,
    DATE_DIFF(snapshot_date, DATE(published_at), DAY) AS age_days,
    LENGTH(title) AS title_len,
    REGEXP_CONTAINS(title, r'\d') AS title_has_number,
    STRPOS(title, '?') > 0 AS title_has_question
  FROM latest
), f AS (
  SELECT f.*, g.views_per_day FROM feats f JOIN gain g USING (video_id)
  WHERE f.age_days >= 90
), p AS (
  SELECT channel_id, is_short, APPROX_QUANTILES(views_per_day, 4)[OFFSET(3)] AS p75 FROM f GROUP BY 1, 2
)
SELECT f.*, f.views_per_day >= p.p75 AS evergreen
FROM f JOIN p USING (channel_id, is_short);

CREATE OR REPLACE MODEL ml.evergreen_bt
OPTIONS (model_type = 'BOOSTED_TREE_CLASSIFIER', input_label_cols = ['evergreen'],
         data_split_method = 'RANDOM', data_split_eval_fraction = 0.2,
         enable_global_explain = TRUE) AS
SELECT evergreen, is_short, duration_bucket, publish_hour, title_len, title_has_number,
       title_has_question
FROM features.longevity_labeled;

-- SELECT * FROM ML.EVALUATE(MODEL ml.evergreen_bt);
-- SELECT * FROM ML.GLOBAL_EXPLAIN(MODEL ml.evergreen_bt);
