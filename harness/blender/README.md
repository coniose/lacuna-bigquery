# How does an AI animate in Blender without broken geometry?

It writes the scene as code, and code can be checked. Before any render, the script measures the scene on many frames: is the subject inside the picture, do parts pass through each other, does it stand on the floor? If a check fails, nothing is rendered and the report says which frame and which part.

## Run the example

You need Blender 4.2 or newer. From the root of the repository:

```
blender -b --factory-startup --python-exit-code 1 --python harness/blender/example_lamp.py -- --out runs/lamp --scale 50
python harness/gates/frames.py runs/lamp/frames --sheet runs/lamp/sheet.png
```

If `blender` is not on your PATH, use the full path of the program. The second command needs `harness/requirements.txt` installed. Open `runs/lamp/sheet.png` to see the result, and `runs/lamp/lamp.blend` to take it apart. Add `--step 1` to render every frame.

## What each file does

| File | What it teaches |
|---|---|
| `example_lamp.py` | One small piece from start to end: skeleton, model, texture, look, animation, checks, render |
| `look.py` | A flat two-tone look with painted wear and an ink outline. One example of a look, meant to be replaced |
| `gates.py` | The checks: `in_frame`, `not_crossing`, `on_ground` |
| `../gates/frames.py` | Checks the finished pictures and builds the contact sheet |

## The order that saves work

1. **Skeleton first.** Decide where things bend, then model each part around its bone.
2. **Rigid parts follow one bone.** A lamp does not need soft skinning. Most objects do not.
3. **Animate with few poses.** Rest, a small move the wrong way, the action, a little too far, settle. The five are in `POSES`.
4. **Check, then render, then look.** The contact sheet shows a whole animation in one picture.

## What the checks do not see

They catch geometry, not taste. A scene can pass everything and still be dull, unreadable or badly timed. `not_crossing` compares surfaces, so a part that sits completely inside another is not reported. That is why a person looks next.

## Try to break it

In `POSES`, change the lower arm at frame 20 from `4` to `80` and run it again. The report names the frame and the parts, and no picture is rendered.
