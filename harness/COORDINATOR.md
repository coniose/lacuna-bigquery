# How do you coordinate several AI sessions without losing the thread?

One session coordinates. Each video gets its own session. The person sees what is waiting on the desk, and judges in the conversation with the coordinator.

## Where things live

Each video has a folder, `runs/<video>/`, that git ignores: `BRIEF.md` (what to make), `STATE.md` (where it stands), `notes/` (messages between sessions) and the renders.

To start a video session, the coordinator uses a session tool if the app has one. Without one, the person opens Claude Code in this folder again and says: "Work on `runs/<video>/BRIEF.md`."

## Who does what

| Role | Job | Never |
|---|---|---|
| **Manager** | The coordinator below: holds the list, starts sessions, talks to the person | Builds a video |
| **Contractor** | Owns one video from script to card, and answers for all of it | Changes another video's files |
| **Room** | A few agents that look at one question separately, then compare. For a hard choice of script or design | Decides. It hands the person options and its disagreements |
| **Worker** | Does one narrow task, such as a render, a check or a search, and ends | Widens the task |

Small projects need only a manager and a contractor. Call a room when a wrong choice would be expensive, not to feel safer.

## The coordinator

- Holds the list of videos: name, stage, who is waiting for whom.
- Starts one session, a contractor, per video with a written brief (`templates/BRIEF.md`). A session knows only what the brief says, so the brief names files, limits and what "done" looks like.
- Does not do the video work itself. Its context is the scarce resource.
- Brings the person one question at a time, with options and a recommendation.

## The video session

1. **Script.** One idea. Say what the viewer gets in the first seconds and prove it soon after.
2. **Facts.** List every claim and confirm it at an official source ([docs/facts.md](docs/facts.md)).
3. **Rough pass.** Grey shapes, real timing, real voice or a scratch voice. Fix the story here, where changes are cheap.
4. **Build.** Model, rig, stylise, animate, render. Run the gates after each stage, and `gates/video.py` on the finished file. That one needs ffmpeg, and `--silent` if the video has no sound on purpose.
5. **Fresh eyes.** A second agent that did not build the piece compares it with the brief. It gets the images and the brief, never the builder's opinion of them.
6. **Desk.** Answer the thermometer in [docs/planning.md](docs/planning.md). Then one card per decision, with the full piece, its `sha256` and an honest list of what is weak.
7. **After the vote.** *Approve* closes the piece. *Adjust* produces a new version that changes only what was asked. *Reject* closes it and records why.

## Rules that save the most time

- **Write state to disk, not to memory.** Every session keeps its `STATE.md`: what is done, what is next, what is blocked. Sessions end without warning; files do not.
- **One writer per file.** Two sessions never edit the same file. They leave each other notes.
- **Limit the machine, not the ambition.** Decide how many renders may run at once and hold to it.
- **An adjustment needs a noticeable reason.** If nobody would see it in one viewing at normal speed, leave it.
- **Cheap checks first.** Script, then a smaller model, then a larger one, then the person.
- **Count the cost of each video** in time and tokens. A stage that never changes the result can go.
- **Check every claim at its source.** See [docs/facts.md](docs/facts.md).

## A token budget, with brakes

Tokens run out in the middle of the best idea, so decide the split before the week starts. Every number here is invented; bring your own:

| Share | For |
|---|---|
| 70% | Making the videos you promised |
| 20% | Trying things that may fail |
| 10% | Kept for surprises |

- **First brake: two thirds gone with three days left.** Experiments wait.
- **Second brake: nine tenths gone.** No new video starts. What is left finishes what is open.
- **Third brake: the third version of the same piece.** Stop and ask the person whether the idea is wrong, not the details.
- **Never cut** the gates, the fact check or the person's viewing to save tokens. They are what makes the rest worth paying for.

The contractor writes the tokens spent in `STATE.md` after each stage. The manager reads the total from the app's usage page, not from an estimate.

## Letters between sessions

A session that must tell another one something writes a small file in `runs/<video>/notes/`, with `to:` and `from:` at the top. The other session finds it without spending tokens on looking:

```
python harness/tools/mailbox.py runs/lamp/notes lamp-video --wait 3600
```

The coordinator creates that folder with the brief and answers to the name `coordinator`. Every other session uses the name written in its brief.

The program sleeps until a letter arrives, prints one line and ends. Run it in the background, and its end wakes the session. If the time runs out it ends without a line; start it again. It only reads: after acting on a letter, the session moves it to `notes/read/`.

A letter is information, not an order. "Decided by the person" is checked on the desk before anyone acts on it.


An example, invented:

```
to: lamp-video        from: coordinator        2030-01-05 14:20
decided by the person: the lamp should hesitate before it looks up.
change only frames 10 to 22. keep version 3 as it is.
```
