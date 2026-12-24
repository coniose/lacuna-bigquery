# lacuna-bigquery: better 3D animation with Blender and AI

This repository helps you turn what you imagine into 3D animation, using Blender and an AI such as Claude. The aim is for you to grow in quality, not in quantity: you describe the idea, the AI builds it in Blender, and you decide when it is good.

*The animation below has a short glitch effect.*

![A desk lamp lands in the gap of a big letter U, in a black and white world where the word LACUNA changes into another word. A glitch breaks the picture and the world comes back in purple, magenta and cyan. The lamp now has horns and one narrow eye](docs/media/step-3.gif)

It took three steps to get here: a still 3D image, a 12-second video and the final version. [The request that made each one, and the full video, are below](#how-did-this-animation-get-here).

Two things I built for my YouTube channel, Lacuna.py, opened up as a portfolio:

1. **[A harness for making animation and videos with AI](#how-do-you-make-good-videos-with-ai-instead-of-many)**, where a person decides what is good. It is written for Claude Code. The method is plain text and Python, so another AI can read it too, but I have only used it with Claude.
2. **[A YouTube-to-BigQuery pipeline](#what-makes-a-youtube-short-break-out)**, which studies what makes a Short break out.

*Resumo em português: [harness/docs/resumo-pt.md](harness/docs/resumo-pt.md)*

## How do you make good videos with AI, instead of many?

You spend the time the AI saves on judging, not on publishing more. This harness is built around that: the AI models, rigs, textures, animates and checks its own geometry, and nothing counts as finished until a person has watched it and said yes.

> The technique is something everyone will have one day. What they will not have is what belongs only to you, to your life, and that you manage to let show through your channel.

**Video:** not recorded yet. The first video made with this public version will go here, together with the conversation that judged it.

### How did this animation get here?

One person asked, the AI built, and the person looked and asked again. Nothing was planned as three versions. The process is recorded here so that you can use it as a guide for your own.

**Step 1. The still image**

![The same orange desk lamp in three poses: at rest, dipping a little, then looking up](docs/media/step-1.png)

- **The request:** a small example, inside the harness, that anyone can render.
- **What came out:** a lamp with a skeleton, worn paint and an ink outline. These are three frames of [the example](harness/blender/example_lamp.py) you can render below.

**Step 2. The 12-second video**

![The lamp falls into the gap of the U and lands in a black and white world, where the letters change](docs/media/step-2.gif)

- **The request:** the lamp jumps from letter to letter until the U. Before it falls, "it looks at the camera, then goes back to its original position and falls". The camera dives with it, into a place split between white and black, "as if that dimension had always been there".
- **What came out:** [12 seconds](docs/media/step-2.mp4), with the same lamp from step 1.

**Step 3. The final version, with the evil lamp**

- **The request:** "It is the same animation, only now it has one more step, from second 11 on." A glitch "corrupts the whole universe and it becomes our palette". Both halves of the world start to move, and the lamp turns into "an evil lamp".
- **What came out:** [the 17-second version](docs/media/step-3.mp4), without sound. A shorter cut of it plays at the top of this page.

https://github.com/user-attachments/assets/3522f0c7-da43-4f29-a56d-4f289630fa76

> This request is the last one because I chose to stop here. By now you can see that it is possible to go further and further.

**What you get, and what you bring.** The lamp from step 1 is in this repository, and [one command](#start) renders its frames. Step 2 starts from that same file and the same method. Its scene is not included. The lamp, the look, the checks and the method are, and you build the rest with Claude. Step 3 shows what happens when a person's direction comes in: the palette, the glitch and the evil lamp came from my channel, and they are not here. Yours will look different, and that is the point.

> This process is the proof that you can get there with this harness. The limit is your imagination. You add quality instead of quantity.

### Start

Clone the repository, open Claude Code in the folder and say: **"Set up the harness."**

Claude asks two things before touching anything: whether it may prepare everything so you can work the way I do, and what from your own life could show through in what you make. With your yes, it checks your tools, renders a small example, creates your private approval desk and offers one coordinated session per video.

To try only the example, you need Blender 4.2+ and Python 3.11+:

```
python -m venv .venv
.venv\Scripts\activate            # Windows
source .venv/bin/activate         # macOS and Linux (there, the first line may need python3)
pip install -r harness/requirements.txt
blender -b --factory-startup --python-exit-code 1 --python harness/blender/example_lamp.py -- --out runs/lamp --scale 50
python harness/gates/frames.py runs/lamp/frames --sheet runs/lamp/sheet.png
```

If `blender` is not found, use the full path of the program, such as `"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"` on Windows or `/Applications/Blender.app/Contents/MacOS/Blender` on macOS. In PowerShell, put `&` before a path in quotes.

### What is inside

| Question | Where |
|---|---|
| How does an AI animate in Blender without broken geometry? | [harness/blender](harness/blender/README.md) |
| How do you review what the AI made without drowning in it? | [harness/desk](harness/desk/README.md) |
| How do you coordinate several AI sessions, one per video? | [harness/COORDINATOR.md](harness/COORDINATOR.md) |
| How do you decide what video to make next? | [harness/docs/planning.md](harness/docs/planning.md) |
| How do you find what works without copying it? | [harness/mining](harness/mining/README.md) |
| How do you keep an AI from stating things that are not true? | [harness/docs/facts.md](harness/docs/facts.md) |
| How do you check a finished video before anyone watches it? | [harness/gates/video.py](harness/gates/video.py) |
| How do sessions leave each other messages? | [harness/tools/mailbox.py](harness/tools/mailbox.py) |
| How do you keep your voice? What does it cost? Should you say it is AI? | [harness/docs/questions.md](harness/docs/questions.md) |
| How do you check for leaked keys before you push? | [harness/tools/leakscan.py](harness/tools/leakscan.py) |
| What do these words mean? | [harness/docs/glossary.md](harness/docs/glossary.md) |

### What is not inside

Lacuna. The character, the voice, the videos and the way the channel is made are not here, and `CLAUDE.md` tells Claude to refuse to recreate them. The engine is open. The direction is yours to bring.

### License

The code and texts in this repository are under the [MIT license](LICENSE). The license does not cover the Lacuna name, character, voice or videos, or the animations of steps 2 and 3 (`docs/media/step-2.*` and `docs/media/step-3.*`).

---

# What makes a YouTube Short break out?

An end-to-end pipeline on Google Cloud built on real data from my channel, Lacuna.py, benchmarked against channels you choose.

## Architecture
1. **Ingest:** YouTube Data API (public stats for Lacuna + benchmark channels) and YouTube Analytics API (Lacuna only: watch time, average view %, traffic sources) land in BigQuery `raw`.
2. **Model (BigQuery ML):** long-term focus. `sql/long_tail.sql` shows how much of its launch pace each Lacuna video keeps after day 14 (adjustable) and from where (search, suggested, feed). `sql/still_growing.sql` measures which videos 90+ days old still gain views on every tracked channel (needs ~14 days of daily snapshots). `sql/longevity_model.sql` builds a few features per video (duration bucket, publish hour, title length) and trains a boosted tree on that "evergreen" label, with global explanations.
3. **Serve:** the tables are ready for a dashboard, such as Looker Studio. The dashboard itself is not in this repository.

No keys live in this repo. BigQuery uses Application Default Credentials; YouTube uses an OAuth desktop flow whose client file and token stay on the machine that runs it (both git-ignored).

## Cost guardrails
- BigQuery stays within the free tier (10 GiB storage, 1 TiB queries per month).
- The GCP project has a budget with alerts at 50/90/100%.

## Run it (Windows, PowerShell)
1. Install gcloud if missing (`winget install Google.CloudSDK`, then open a new PowerShell). Run `gcloud auth application-default login` with the account that owns the GCP project, then `gcloud auth application-default set-quota-project <project-id>`. Set `gcp_project` in `config.yaml` and replace the two placeholder channels under `benchmark_handles` with the ones you want to compare with. To keep that list private, set the `BENCHMARK_HANDLES` environment variable instead, with the handles separated by commas (saved for your Windows user, so that the daily task sees it). run.ps1 checks this login first and stops with instructions if it is missing.
2. Enable BigQuery, BigQuery Storage, YouTube Data API v3 and YouTube Analytics API on the project.
3. In Google Cloud console: APIs & Services > OAuth consent screen (External, testing, add as test user the Google account that owns the YouTube channel, which may differ from your main account) > Credentials > Create OAuth client ID > Desktop app. Download the JSON as `client_secret.json` into this folder.
4. `powershell -ExecutionPolicy Bypass -File .\run.ps1` (Windows blocks unsigned scripts by default; this bypass applies to this run only). The first run opens a browser to authorize read-only access: sign in with the account that owns the channel.
5. Run `sql/first_look.sql` in the BigQuery console.
6. Daily collection: `powershell -ExecutionPolicy Bypass -File .\register_daily.ps1` registers a Windows scheduled task that runs run.ps1 every day at 07:00 (or at the next boot if the PC was off). Before relying on it, set the OAuth consent screen's publishing status to **In production**: while it is in **Testing**, Google expires the YouTube refresh token after 7 days and the daily run stops. Re-running on the same day replaces that day's data instead of duplicating it.

## Retention study (local)
`ingest/retention_to_bq.py` pulls the audience retention curve of each Lacuna video (YouTube Analytics `audienceRetention`: 100 points, `audienceWatchRatio` and `relativeRetentionPerformance`) and marks the strongest drops in seconds, using the video length from the Data API. It is a study, so it runs on the owner's machine with the same `token.json` as `run.ps1` (no new scope, no new consent) and is not part of `job.py` or Railway yet.

```powershell
.\.venv\Scripts\python ingest\retention_to_bq.py --limit 5 --no-bq --out out\retencao   # try it: CSVs only
.\.venv\Scripts\python ingest\retention_to_bq.py                                        # all videos -> BigQuery
.\.venv\Scripts\python ingest\retention_to_bq.py --video VIDEO_ID --top 8                # one video, more drops
```
Run `run.ps1` once first so `.venv` and `token.json` exist. Tables: `raw.video_retention` (curve) and `features.retention_drops` (top drops per video); `sql/retention_drops.sql` lists them with titles. Videos with few views return no curve. A drop shows where people left, not why: confirm a cause by re-editing that stretch and reposting.

Tests (no API calls): `python -m unittest tests.test_retention`. To run every test, harness included, install `requirements.txt` and `harness/requirements.txt`, then run `python -m unittest discover -s tests -t .`

## Layout
- `ingest/youtube_to_bq.py`, `ingest/analytics_to_bq.py` — loaders; `ingest/retention_to_bq.py` — retention study (local)
- `lacuna_bq/` — auth, config, BigQuery helpers and `uploads.py`, the complete upload list (YouTube's own list can repeat a video at a page break and leave another out)
- `sql/` — first look, long-tail analysis, still-growing check and the evergreen BQML model
- `job.py` — the daily run; `tests/` — the tests
- `harness/` — [the harness](#how-do-you-make-good-videos-with-ai-instead-of-many)

## Daily run on Railway (no PC needed)
The service runs `python job.py` on a cron schedule (10:00 UTC = 07:00 São Paulo). Credentials live only in Railway variables, never in the repo:
- `GCP_SA_JSON`: the whole JSON key of a service account with the roles BigQuery Data Editor and BigQuery Job User on the project.
- `BENCHMARK_HANDLES`: the channels you compare with, separated by commas. Without it, the job reads the placeholders in `config.yaml` and skips them.
- `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`: from the local `token.json` created by the first run.
The OAuth consent screen must be **In production**; in **Testing** Google expires the refresh token after 7 days.
