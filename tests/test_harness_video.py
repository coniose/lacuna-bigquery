import contextlib
import io
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np

from harness.gates import video
from harness.tools import mailbox


def call(module, *arguments):
    out = io.StringIO()
    with mock.patch.object(sys, "argv", ["x", *map(str, arguments)]), contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = module.main()
    return code, out.getvalue()


class Mailbox(unittest.TestCase):
    def setUp(self):
        place = tempfile.TemporaryDirectory()
        self.addCleanup(place.cleanup)
        self.folder = pathlib.Path(place.name)

    def write(self, name, text, age=60, encoding="utf-8"):
        path = self.folder / name
        path.write_text(text, encoding=encoding)
        when = path.stat().st_mtime - age
        os.utime(path, (when, when))

    def names(self, me="lamp", **more):
        return [path.name for path, _ in mailbox.letters(self.folder, me, **more)]

    def test_only_letters_for_me_oldest_first(self):
        self.write("new.md", "to: Lamp        from: coordinator        2030-01-05 14:20\nhello")
        self.write("old.md", "# Title\nfrom: desk\nto: boat, lamp\n", age=90)
        self.write("other.md", "to: lamp-two\n")
        self.write("picture.png", "to: lamp\n")
        self.assertEqual(self.names(), ["old.md", "new.md"])
        self.assertEqual(mailbox.letters(self.folder, "lamp")[1][1], "coordinator")

    def test_fields_on_one_line_with_single_spaces(self):
        self.write("a.md", "to: lamp from: the boat\n")
        self.assertEqual([sender for _, sender in mailbox.letters(self.folder, "lamp")], ["the boat"])

    def test_decorated_addresses(self):
        for text in ("**to:** lamp", "**To**: lamp **From:** desk", "to: **lamp**", "to: `lamp`", "to: [boat, lamp]", "to: @lamp.",
                     "to: boat; lamp", "to: boat,  lamp   from: desk", "to: lamp | from: desk", "> to: \"lamp\"", "to:"):
            self.write("a.md", text + "\n")
            self.assertEqual(self.names(), ["a.md"], text)
        self.write("a.md", "to: **lamp-two**, boat\n")
        self.assertEqual(self.names(), [])

    def test_everyone_and_nobody(self):
        self.write("all.md", "to: all\n")
        self.write("lost.md", "somebody forgot the address and wants to: nap\n")
        self.write("windows.txt", "to: lamp\n", encoding="utf-16")
        self.assertEqual(sorted(self.names()), ["all.md", "lost.md", "windows.txt"])

    def test_a_letter_still_being_written_waits(self):
        self.write("now.md", "to: lamp\n", age=0)
        self.assertEqual((self.names(), self.names(settle=60)), (["now.md"], []))

    def test_read_letters_are_quiet_and_nothing_is_touched(self):
        (self.folder / "read").mkdir()
        self.write("read/done.md", "to: lamp\n")
        self.assertEqual(call(mailbox, self.folder, "lamp"), (1, ""))
        self.write("a.md", "to: lamp\n")
        code, out = call(mailbox, self.folder, "lamp", "--wait", 5)
        self.assertEqual((code, out.count("LETTER"), (self.folder / "a.md").is_file()), (0, 1, True))

    def test_missing_folder(self):
        self.assertEqual(call(mailbox, self.folder / "nowhere", "lamp")[0], 2)


class VoiceScraps(unittest.TestCase):
    def wave(self, *parts):
        rng = np.random.default_rng(1)
        return np.concatenate([rng.normal(0, level, int(seconds * video.RATE)) for seconds, level in parts]).astype("f4")

    def test_a_scrap_between_pauses_is_found(self):
        self.assertEqual(video.scraps(self.wave((2, .1), (.5, 0), (.05, .05), (.5, 0), (2, .1))), [2.5])

    def test_words_and_close_syllables_are_not(self):
        self.assertEqual(video.scraps(self.wave((2, .1), (.5, 0), (.3, .1), (.5, 0), (.05, .1), (.1, 0), (2, .1))), [])

    def test_silence_and_nothing(self):
        self.assertEqual((video.scraps(np.zeros(16000, "f4")), video.scraps(np.zeros(0, "f4"))), ([], []))


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs ffmpeg")
class Video(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        place = tempfile.TemporaryDirectory()
        cls.addClassCleanup(place.cleanup)
        cls.folder = pathlib.Path(place.name)

    def make(self, name, picture, volume=None):
        path = self.folder / name
        sound = ["-f", "lavfi", "-i", f"sine=1000:d=4,volume={volume}dB"] if volume is not None else []
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", picture, *sound, str(path)], check=True)
        return path

    def test_good_video_passes_and_the_fingerprint_holds(self):
        path = self.make("good.mkv", "testsrc=s=160x90:d=4", 7)
        code, out = call(video, path, "--voice", path)
        self.assertEqual(code, 0, out)
        digest = out.split()[-1]
        self.assertEqual(call(video, path, "--expect", digest)[0], 0)
        self.assertIn("not the file", call(video, path, "--expect", "0" * 64)[1])

        self.assertEqual(call(video, path, "--expect", "")[0], 2)

    def test_a_file_cut_in_half_fails(self):
        for name, extra in (("whole.mp4", ["-movflags", "+faststart"]), ("whole.mkv", [])):
            path = self.folder / name
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=320x180:d=6", "-f", "lavfi", "-i", "sine=1000:d=6,volume=7dB",
                            *extra, str(path)], check=True)
            self.assertEqual(call(video, path)[0], 0)
            data = path.read_bytes()
            path.write_bytes(data[:len(data) * 2 // 3])
            code, out = call(video, path)
            self.assertNotEqual(code, 0, out)

    def test_cover_art_is_not_a_picture(self):
        cover, path = self.folder / "cover.png", self.folder / "song.m4a"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=64x64:d=1", "-frames:v", "1", str(cover)], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=1000:d=4,volume=7dB", "-i", str(cover), "-map", "0", "-map", "1",
                        "-c:v", "copy", "-disposition:v", "attached_pic", str(path)], check=True)
        self.assertIn("no picture", call(video, path)[1])

    def test_quiet_and_frozen_to_the_end(self):
        code, out = call(video, self.make("bad.mkv", "color=red:s=160x90:d=4", -20))
        self.assertEqual((code, "loudness" in out, "frozen from 0.0 s" in out), (1, True, True), out)

    def test_black(self):
        path = self.make("black.mkv", "testsrc=s=160x90:d=4,drawbox=c=black:t=fill:enable='between(t,1,2)'")
        code, out = call(video, path, "--silent")
        self.assertEqual((code, "black from 1.0 s" in out), (1, True), out)

    def test_no_sound_and_not_a_video(self):
        self.assertIn("no sound", call(video, self.make("mute.mkv", "testsrc=s=160x90:d=4"))[1])
        text = self.folder / "text.mp4"
        text.write_text("hello")
        self.assertEqual((call(video, text)[0], call(video, self.folder / "none.mp4")[0]), (2, 2))


if __name__ == "__main__":
    unittest.main()
