"""Picture gates: checks a folder of rendered frames and builds one contact sheet to look at.

    python harness/gates/frames.py runs/lamp/frames --sheet runs/lamp/sheet.png

Finds frames that are black, blown out or empty, and neighbours that are identical (a stuck render).
Exit code 0 means it passed.
"""
import argparse
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw


def grey(path, width=160):
    image = Image.open(path).convert("L")
    return np.asarray(image.resize((width, max(1, round(width * image.height / image.width)))), dtype=float)


def check(paths, allow_still=False):
    problems, previous = [], None
    if not paths:
        return ["no frames found"]
    for path in paths:
        now = grey(path)
        if now.mean() < 10:
            problems.append(f"{path.name}: black")
        elif now.mean() > 246:
            problems.append(f"{path.name}: blown out")
        elif now.std() < 5:
            problems.append(f"{path.name}: empty, nothing stands out")
        if previous is not None and not allow_still and now.shape == previous.shape and np.abs(now - previous).max() < 1:
            problems.append(f"{path.name}: identical to the frame before")
        previous = now
    return problems


def sheet(paths, target, columns=6, width=220):
    images = [Image.open(p).convert("RGB") for p in paths]
    height = round(width * images[0].height / images[0].width)
    rows = -(-len(images) // columns)
    page = Image.new("RGB", (columns * width, rows * (height + 18)), "white")
    draw = ImageDraw.Draw(page)
    for i, (path, image) in enumerate(zip(paths, images)):
        x, y = i % columns * width, i // columns * (height + 18)
        page.paste(image.resize((width, height), Image.LANCZOS), (x, y + 18))
        draw.text((x + 4, y + 3), path.stem, fill="black")
    pathlib.Path(target).parent.mkdir(parents=True, exist_ok=True)
    page.save(target)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder")
    parser.add_argument("--sheet")
    parser.add_argument("--allow-still", action="store_true", help="identical neighbours are intended")
    options = parser.parse_args()
    paths = sorted(pathlib.Path(options.folder).glob("*.png"))
    problems = check(paths, options.allow_still)
    if options.sheet and paths:
        sheet(paths, options.sheet)
    print("FRAMES", "PASS" if not problems else "FAIL", *problems, sep="\n  ")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
