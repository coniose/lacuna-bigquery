# How do you coordinate several AI sessions without losing the thread?

One session coordinates. Each video gets its own session. The person sees what is waiting on the desk, and judges in the conversation with the coordinator.

## Where things live

Each video has a folder, `runs/<video>/`, that git ignores: `BRIEF.md` (what to make), `STATE.md` (where it stands), `notes/` (messages between sessions) and the renders.

To start a video session, the coordinator uses a session tool if the app has one. Without one, the person opens Claude Code in this folder again and says: "Work on `runs/<video>/BRIEF.md`."

## The coordinator

- Holds the list of videos: name, stage, who is waiting for whom.
- Starts one session per video with a written brief (`templates/BRIEF.md`). A session knows only what the brief says, so the brief names files, limits and what "done" looks like.
- Does not do the video work itself. Its context is the scarce resource.
- Brings the person one question at a time, with options and a recommendation.

## The video session

1. **Script.** One idea. Say what the viewer gets in the first seconds and prove it soon after.
2. **Rough pass.** Grey shapes, real timing, real voice or a scratch voice. Fix the story here, where changes are cheap.
3. **Build.** Model, rig, stylise, animate, render. Run the gates after each stage.
4. **Fresh eyes.** A second agent that did not build the piece compares it with the brief. It gets the images and the brief, never the builder's opinion of them.
5. **Desk.** One card per decision, with the full piece and an honest list of what is weak.
6. **After the vote.** *Approve* closes the piece. *Adjust* produces a new version that changes only what was asked. *Reject* closes it and records why.

## Rules that save the most time

- **Write state to disk, not to memory.** Every session keeps its `STATE.md`: what is done, what is next, what is blocked. Sessions end without warning; files do not.
- **One writer per file.** Two sessions never edit the same file. They leave each other notes.
- **Limit the machine, not the ambition.** Decide how many renders may run at once and hold to it.
- **An adjustment needs a noticeable reason.** If nobody would see it in one viewing at normal speed, leave it.
- **Cheap checks first.** Script, then a smaller model, then a larger one, then the person.
- **Count the cost of each video** in time and tokens. A stage that never changes the result can go.

## Example note between sessions (invented)

```
to: lamp-video        from: coordinator        2030-01-05 14:20
decided by the person: the lamp should hesitate before it looks up.
change only frames 10 to 22. keep version 3 as it is.
```
