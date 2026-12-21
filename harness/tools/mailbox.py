"""Letters between sessions: says when there is one for you, without spending tokens on looking.

    python harness/tools/mailbox.py runs/lamp/notes lamp-video                 look once
    python harness/tools/mailbox.py runs/lamp/notes lamp-video --wait 3600     sleep until one arrives

A letter is a .md or .txt file directly in the folder, with a line such as `to: lamp-video, coordinator` near
the top. `to: all` reaches everyone. A letter that names nobody is shown to everyone, so that it does not get lost.

This program only reads. It never moves, changes or deletes a letter. When you have acted on one, move it to
a `read` folder next to it, and it stops being announced. Exit code 0 means there is a letter, 1 that there is none.
"""
import argparse
import pathlib
import re
import sys
import time

VALUE = r"[*_]*:[*_]*[ \t]*(\S.*?)[ \t]*(?=(?<![,;])[ \t]{2}|[ \t][|*_]*\w+[*_]*:|$)"
TO = re.compile(r"(?im)^\W*to" + VALUE)  # starts its line, so that "I want to: ..." is not an address
FROM = re.compile(r"(?im)\bfrom" + VALUE)
DECORATION = " \t*_`\"'[](){}<>@.|"
SETTLE = 2  # seconds without changes before a letter counts as finished


def head(path):
    data = path.read_bytes()[:4000]
    text = data.decode("utf-16" if data[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig", "replace")
    return "\n".join(text.splitlines()[:10])


def letters(folder, me, settle=0):
    """[(path, sender)] for every letter addressed to `me`, oldest first."""
    found = []
    for path in pathlib.Path(folder).iterdir():
        try:
            if path.suffix.lower() not in (".md", ".txt") or not path.is_file():
                continue
            changed = path.stat().st_mtime
            if 0 <= time.time() - changed < settle:
                continue  # somebody may still be writing it
            top = head(path)
        except OSError:
            continue  # moved or locked between the listing and the reading
        to, sender = TO.search(top), FROM.search(top)
        names = {name.strip(DECORATION).casefold() for name in re.split("[,;|]", to[1])} - {""} if to else set()
        if not names or names & {me.strip(DECORATION).casefold(), "all"}:
            found.append((changed, path, sender[1].strip(DECORATION) if sender else "unsigned"))
    return [(path, sender) for _, path, sender in sorted(found)]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder")
    parser.add_argument("me", help="the name other sessions write after `to:`")
    parser.add_argument("--wait", type=float, default=0, metavar="SECONDS", help="keep looking for this long")
    parser.add_argument("--every", type=float, default=15, metavar="SECONDS", help="pause between looks (default 15)")
    options = parser.parse_args()
    if not pathlib.Path(options.folder).is_dir():
        print(f"no such folder: {options.folder}", file=sys.stderr)
        return 2
    end = time.monotonic() + options.wait
    while True:
        found = letters(options.folder, options.me, SETTLE if options.wait else 0)
        left = end - time.monotonic()
        if found or left <= 0:
            break
        time.sleep(min(max(options.every, 1), left))
    for path, sender in found:
        print(f"LETTER {path.as_posix()} (from {sender})")
    return 0 if found else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
