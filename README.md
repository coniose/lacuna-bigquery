# lacuna-bigquery

What makes a YouTube Short break out? An end-to-end pipeline on Google Cloud built on real data from my channel, Lacuna.py, benchmarked against large Brazilian GTA channels.

## Architecture
1. **Ingest:** YouTube Data API (public stats for Lacuna + benchmark channels) and YouTube Analytics API (Lacuna only: watch time, average view %, traffic sources) land in BigQuery `raw`.
2. **Transform (PySpark on Serverless Spark):** latest snapshot per video, features such as topic, hook type, duration bucket, publish hour, title length -> `features`.
3. **Model (BigQuery ML):** long-term focus. `sql/long_tail.sql` shows how much of its launch pace each Lacuna video keeps after day 14 (adjustable) and from where (search, suggested, feed). `sql/still_growing.sql` measures which videos 90+ days old still gain views on every tracked channel (needs ~14 days of daily snapshots). `sql/longevity_model.sql` trains a boosted tree on that "evergreen" label, with global explanations.
4. **Serve:** Looker Studio dashboard, and an MCP tool so content agents can ask which topics are breaking out.

No keys live in this repo. BigQuery uses Application Default Credentials; YouTube uses an OAuth desktop flow whose client file and token stay on the machine that runs it (both git-ignored).

## Cost guardrails
- BigQuery stays within the free tier (10 GiB storage, 1 TiB queries per month).
- Serverless Spark runs a few minutes per day on the minimum profile.
- The GCP project has a budget with alerts at 50/90/100%.

## Run it (Windows, PowerShell)
1. Install gcloud if missing (`winget install Google.CloudSDK`, then open a new PowerShell). Run `gcloud auth application-default login` with the account that owns the GCP project, then `gcloud auth application-default set-quota-project <project-id>`. Set `gcp_project` in `config.yaml`. run.ps1 checks this login first and stops with instructions if it is missing.
2. Enable BigQuery, BigQuery Storage, YouTube Data API v3 and YouTube Analytics API on the project.
3. In Google Cloud console: APIs & Services > OAuth consent screen (External, testing, add as test user the Google account that owns the YouTube channel, which may differ from your main account) > Credentials > Create OAuth client ID > Desktop app. Download the JSON as `client_secret.json` into this folder.
4. `powershell -ExecutionPolicy Bypass -File .\run.ps1` (Windows blocks unsigned scripts by default; this bypass applies to this run only). The first run opens a browser to authorize read-only access: sign in with the account that owns the channel.
5. Run `sql/first_look.sql` in the BigQuery console.
6. Daily collection: `powershell -ExecutionPolicy Bypass -File .\register_daily.ps1` registers a Windows scheduled task that runs run.ps1 every day at 07:00 (or at the next boot if the PC was off). Before relying on it, set the OAuth consent screen's publishing status to **In production**: while it is in **Testing**, Google expires the YouTube refresh token after 7 days and the daily run stops. Re-running on the same day replaces that day's data instead of duplicating it.

## Retention study (local, Skynet)
`ingest/retention_to_bq.py` pulls the audience retention curve of each Lacuna video (YouTube Analytics `audienceRetention`: 100 points, `audienceWatchRatio` and `relativeRetentionPerformance`) and marks the strongest drops in seconds, using the video length from the Data API. It is a study, so it runs on the owner's machine with the same `token.json` as `run.ps1` (no new scope, no new consent) and is not part of `job.py` or Railway yet.

```powershell
.\.venv\Scripts\python ingest\retention_to_bq.py --limit 5 --no-bq --out out\retencao   # try it: CSVs only
.\.venv\Scripts\python ingest\retention_to_bq.py                                        # all videos -> BigQuery
.\.venv\Scripts\python ingest\retention_to_bq.py --video VIDEO_ID --top 8                # one video, more drops
```
Run `run.ps1` once first so `.venv` and `token.json` exist. Tables: `raw.video_retention` (curve) and `features.retention_drops` (top drops per video); `sql/retention_drops.sql` lists them with titles. Videos with few views return no curve. A drop shows where people left, not why: confirm a cause by re-editing that stretch and reposting.

Tests (no API calls): `python -m unittest discover -s tests -t .`

## Layout
- `ingest/youtube_to_bq.py`, `ingest/analytics_to_bq.py` — loaders; `ingest/retention_to_bq.py` — retention study (local)
- `lacuna_bq/` — auth, config, BigQuery helpers
- `spark/features.py` — PySpark feature job
- `sql/` — first look, long-tail analysis, still-growing check and the evergreen BQML model

## Daily run on Railway (no PC needed)
The service runs `python job.py` on a cron schedule (10:00 UTC = 07:00 São Paulo). Credentials live only in Railway variables, never in the repo:
- `GCP_SA_JSON`: the whole JSON key of a service account with the roles BigQuery Data Editor and BigQuery Job User on the project.
- `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`: from the local `token.json` created by the first run.
The OAuth consent screen must be **In production**; in **Testing** Google expires the refresh token after 7 days.
