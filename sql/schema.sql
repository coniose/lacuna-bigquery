CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS features;
CREATE SCHEMA IF NOT EXISTS ml;

-- tables are created by the loaders; kept here for reference
CREATE TABLE IF NOT EXISTS raw.video_snapshots (
  snapshot_date DATE, channel_id STRING, video_id STRING, published_at TIMESTAMP,
  channel_title STRING, is_own_channel BOOL, title STRING, description STRING, tags ARRAY<STRING>, duration_s INT64, is_short BOOL,
  views INT64, likes INT64, comments INT64, privacy_status STRING, publish_at TIMESTAMP
) PARTITION BY snapshot_date CLUSTER BY channel_id, video_id;

-- the whole channel per day (ingest/analytics_to_bq.py). It also counts videos that left the upload list,
-- so it can be higher than the sum of raw.video_daily.
CREATE TABLE IF NOT EXISTS raw.channel_daily (
  day DATE, views INT64, minutes_watched FLOAT64, likes INT64, subscribers_gained INT64, subscribers_lost INT64,
  loaded_at TIMESTAMP
) PARTITION BY day;

-- retention study (ingest/retention_to_bq.py, run locally)
CREATE TABLE IF NOT EXISTS raw.video_retention (
  snapshot_date DATE, video_id STRING, duration_s INT64, elapsed_ratio FLOAT64, elapsed_s FLOAT64,
  audience_watch_ratio FLOAT64, relative_retention_performance FLOAT64, loaded_at TIMESTAMP
) PARTITION BY snapshot_date;
CREATE TABLE IF NOT EXISTS features.retention_drops (
  snapshot_date DATE, video_id STRING, rank INT64, from_ratio FLOAT64, to_ratio FLOAT64,
  from_s FLOAT64, to_s FLOAT64, watch_before FLOAT64, watch_after FLOAT64, drop_abs FLOAT64, drop_rel FLOAT64
) PARTITION BY snapshot_date;
