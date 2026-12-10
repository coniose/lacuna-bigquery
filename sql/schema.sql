CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS features;
CREATE SCHEMA IF NOT EXISTS ml;

-- tables are created by the loaders; kept here for reference
CREATE TABLE IF NOT EXISTS raw.video_snapshots (
  snapshot_date DATE, channel_id STRING, video_id STRING, published_at TIMESTAMP,
  channel_title STRING, is_own_channel BOOL, title STRING, description STRING, tags ARRAY<STRING>, duration_s INT64, is_short BOOL,
  views INT64, likes INT64, comments INT64
) PARTITION BY snapshot_date CLUSTER BY channel_id, video_id;
