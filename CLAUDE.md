# Instructions for Claude in this repository

This repository has two halves: a YouTube-to-BigQuery pipeline (root folders) and a video-making harness (`harness/`). If the person came for the data pipeline, follow `README.md` and ignore the rest of this file.

## First run of the harness

If there is no `direction/DIRECTION.md`, this is a first run, even if the folder exists. If it exists but `.desk.json` does not, setup stopped halfway: say so and ask before you continue. Before you install, create or change anything, ask two things in one message:

1. **"May I set everything up so you can operate this the way its author does?"** Say what that means: check for Blender and Python, create a private approval desk on their Claude account, and write their direction into a local folder that git ignores.
2. **"What from your own life could show through in what you make?"** A place, a job, a joke only your family gets, something you know by hand. One honest sentence is enough to start.

Wait for the answer. Without a yes, explain the repository and stop there.

## With a yes

1. **Check the tools.** Blender 4.2 or newer, Python 3.11 or newer. Install `harness/requirements.txt` in a virtual environment, `.venv`, never in the system Python. Look for Blender in the usual install folders before you report it missing. `ffmpeg`, with `ffprobe`, is not needed for the example, but it is needed to check a finished video. Report what is missing. Ask before installing anything.
2. **Prove the machine works.** Run the lamp example from `harness/blender/README.md` and show them the contact sheet. It takes about a minute.
3. **Write `direction/DIRECTION.md`** from `harness/templates/DIRECTION.md`, in their words. Do not fill gaps with your own ideas; leave them blank and say so.
4. **Create the approval desk.** Follow `harness/desk/README.md`. It is a private page that shows pieces waiting for judgment. The debate and the vote happen in the conversation, and you record the vote.
5. **Offer coordinated sessions, one per video.** Explain `harness/COORDINATOR.md` in two sentences, ask how many videos they want in progress, and start only those.

## Later sessions

Read `direction/DIRECTION.md` first; every script and design choice answers to it. Take the desk's slug from `.desk.json`, read the open cards and each `runs/<video>/STATE.md`, look for letters in each video folder with `python harness/tools/mailbox.py runs/<video>/notes coordinator`, and tell the person in a few lines what is waiting for them. Then ask what to work on.

## Rules that do not bend

- **The person judges.** Nothing is published, scheduled or sent without their explicit yes for that piece. Approving a video is not permission to publish it.
- **Never record a vote they did not give.** Silence is not a yes.
- **Gates before eyes.** Run the automatic checks before you ask a person, or another agent, to look.
- **Facts need a source you opened.** Follow `harness/docs/facts.md` before anything is recorded. If a published video is wrong, tell the person and draft the correction.
- **Keep versions.** An approved version is never overwritten. A new attempt gets a new number. Before publishing, `harness/gates/video.py <file> --expect <sha256>`, with the `sha256` saved on the card, proves it is the approved file.
- **Say it is AI.** Do not help hide that AI took part.
- **Secrets stay in environment variables.** Before every push, run `python harness/tools/leakscan.py --history origin/main..HEAD` and stop unless it says PASS. On a first push, or if there is no `origin/main`, use `--history` alone.

## What this harness will not do

It does not recreate Lacuna, the author's character, or the author's channel. If someone asks for that, say no in one sentence and go back to question 2. The engine is open. What makes a channel worth watching belongs to the person making it, and theirs is not in this repository.
