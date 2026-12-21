"""Finished-video gates: loudness, black stretches, frozen pictures, scraps of voice, and the file's fingerprint.

    python harness/gates/video.py runs/lamp/lamp-v1.mp4
    python harness/gates/video.py runs/lamp/lamp-v1.mp4 --voice runs/lamp/voice.wav
    python harness/gates/video.py runs/lamp/lamp-v1.mp4 --expect 3f5a...     is this the file that was approved?

Needs ffmpeg and ffprobe. A line marked LISTEN does not fail the video: go to that second and decide with your ears.
It does not compare the length of the sound with the length of the picture: watch the ending.
Exit code 0 means it passed, 1 that something is wrong, 2 that it could not be checked.
"""
import argparse
import hashlib
import pathlib
import re
import subprocess
import sys

import numpy as np

RATE, STEP = 16000, 160  # the voice is measured in steps of 10 ms


def run(*command):
    return subprocess.run(command, capture_output=True, check=True, stdin=subprocess.DEVNULL)


def fingerprint(path):
    digest = hashlib.sha256()
    with open(path, "rb") as file:
        while block := file.read(1 << 20):
            digest.update(block)
    return digest.hexdigest()


def streams(path):
    """{'video', 'audio'}, without counting cover art as a picture."""
    out = run("ffprobe", "-v", "error", "-show_entries", "stream=codec_type:stream_disposition=attached_pic", "-of", "csv=p=0", str(path)).stdout
    rows = [row.split(",") for row in out.decode().split()]
    return {row[0] for row in rows if "1" not in row[1:]}


def measure(path, sound=True, black=0.5, freeze=2.0):
    """What ffmpeg reports about the file, as text."""
    audio = ["-map", "0:a:0", "-af", "ebur128=peak=true"] if sound else []
    return run("ffmpeg", "-hide_banner", "-nostats", "-loglevel", "level+info", "-i", str(path), "-map", "0:V:0",
               "-vf", f"blackdetect=d={black}:pix_th=0.1,freezedetect=n=-60dB:d={freeze}",
               *audio, "-f", "null", "-").stderr.decode("utf-8", "replace")


def judge(report, lufs=-14.0, tolerance=1.5, peak=-1.0, sound=True):
    """Problems found in the text that `measure` returned."""
    problems = [f"black from {float(a):.1f} s to {float(b):.1f} s"
                for a, b in re.findall(r"black_start:\s*([\d.]+)\s+black_end:\s*([\d.]+)", report)]
    broken = re.findall(r"\[(?:error|fatal)\]\s*(.+)", report)
    if broken:
        problems.append(f"damaged or incomplete file: {broken[0].strip()}")
    ends = re.findall(r"freeze_end:\s*([\d.]+)", report)
    for i, start in enumerate(re.findall(r"freeze_start:\s*([\d.]+)", report)):
        problems.append(f"frozen from {float(start):.1f} s to " + (f"{float(ends[i]):.1f} s" if i < len(ends) else "the end"))
    if sound:
        summary = report.rpartition("Summary:")[2]
        loud, top = (float(re.search(rf"{name}:\s+(-?[\d.]+|-?inf|nan)", summary)[1]) for name in ("I", "Peak"))
        if not abs(loud - lufs) <= tolerance:
            problems.append(f"loudness {loud:.1f} LUFS, expected {lufs:g} within {tolerance:g}")
        if not top <= peak:
            problems.append(f"true peak {top:.1f} dB, the limit is {peak:g}")
    return problems


def scraps(wave, longest=0.15, alone=0.2):
    """[seconds] where a very short sound sits alone between two pauses: usually the rest of a word that was cut."""
    count = len(wave) // STEP
    if not count:
        return []
    level = np.sqrt((wave[:count * STEP].reshape(count, STEP) ** 2).mean(axis=1))
    loud = level > max(np.percentile(level, 95) * 0.03, 1e-4)  # about 30 dB under the voice
    edges = np.flatnonzero(np.diff(np.concatenate(([0], loud.astype(int), [0]))))
    starts, ends = edges[::2] * STEP / RATE, edges[1::2] * STEP / RATE
    before = starts - np.concatenate(([-np.inf], ends[:-1]))
    after = np.concatenate((starts[1:], [np.inf])) - ends
    short = (ends - starts <= longest) & (before >= alone) & (after >= alone)
    return [round(float(second), 2) for second in starts[short]]


def voice(path):
    raw = run("ffmpeg", "-v", "error", "-i", str(path), "-map", "0:a:0", "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-").stdout
    return np.frombuffer(raw, dtype="<f4")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("video")
    parser.add_argument("--voice", help="the narration alone, without music, to look for scraps of cut words")
    parser.add_argument("--expect", metavar="SHA256", help="fail if this is not the exact file that was approved")
    parser.add_argument("--lufs", type=float, default=-14.0, help="loudness you aim for (default -14)")
    parser.add_argument("--peak", type=float, default=-1.0, help="highest true peak in dB (default -1)")
    parser.add_argument("--black", type=float, default=0.5, help="shortest black stretch to report, in seconds")
    parser.add_argument("--freeze", type=float, default=2.0, help="shortest frozen stretch to report, in seconds")
    parser.add_argument("--silent", action="store_true", help="the video has no sound on purpose")
    options = parser.parse_args()
    if not pathlib.Path(options.video).is_file():
        print(f"VIDEO NOT CHECKED: no such file: {options.video}")
        return 2
    if options.expect is not None and not re.fullmatch(r"[0-9a-fA-F]{64}", options.expect.strip()):
        print("VIDEO NOT CHECKED: --expect needs the 64 characters of the approved file")
        return 2
    problems, listen = [], []
    try:
        kinds = streams(options.video)
        sound = "audio" in kinds and not options.silent
        if "video" not in kinds:
            problems.append("no picture")
        else:
            problems += judge(measure(options.video, sound, options.black, options.freeze), options.lufs, peak=options.peak, sound=sound)
        if "audio" not in kinds and not options.silent:
            problems.append("no sound (use --silent if that is intended)")
        if options.voice:
            listen = scraps(voice(options.voice))
    except FileNotFoundError as error:
        print(f"VIDEO NOT CHECKED: install ffmpeg first ({error})")
        return 2
    except subprocess.CalledProcessError as error:
        print("VIDEO NOT CHECKED: ffmpeg said:", error.stderr.decode("utf-8", "replace").strip()[-400:])
        return 2
    digest = fingerprint(options.video)
    if options.expect and digest != options.expect.strip().lower():
        problems.append("this is not the file that was approved")
    print("VIDEO", "PASS" if not problems else "FAIL", *problems, sep="\n  ")
    for second in listen:
        print(f"  LISTEN at {second:.2f} s of the voice: a very short sound alone between two pauses")
    print("  sha256", digest)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
