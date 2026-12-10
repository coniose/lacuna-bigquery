"""Daily job for Railway cron: runs both loaders and exits non-zero if either fails."""
import subprocess
import sys

for script in ("ingest/youtube_to_bq.py", "ingest/analytics_to_bq.py"):
    print(f"== {script}", flush=True)
    rc = subprocess.call([sys.executable, script])
    if rc != 0:
        print(f"{script} failed with exit code {rc}", flush=True)
        sys.exit(rc)
print("OK: daily load finished", flush=True)
