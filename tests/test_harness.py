import contextlib
import datetime as dt
import io
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np
from PIL import Image
from PIL.PngImagePlugin import PngInfo

from harness.gates import frames
from harness.mining import outliers
from harness.tools import leakscan

TODAY = dt.date(2030, 1, 31)


def video(views, channel="@a", secs=30, age=30, **more):
    return {"channel": channel, "views": views, "seconds": secs, "published": TODAY - dt.timedelta(days=age), **more}


class Outliers(unittest.TestCase):
    def test_duration(self):
        self.assertEqual([outliers.seconds(x) for x in ("PT1M5S", "PT2H", "P1DT1S", "P0D", None)], [65, 7200, 86401, 0, 0])

    def test_small_channel_can_win(self):
        small = [video(100) for _ in range(6)] + [video(900, id="hit")]
        giant = [video(1_000_000, "@b") for _ in range(6)] + [video(2_000_000, "@b")]
        best = outliers.score(small + giant, TODAY)[0]
        self.assertEqual((best["id"], best["usual"], best["score"]), ("hit", 100, 9))

    def test_formats_do_not_mix(self):
        videos = [video(100) for _ in range(6)] + [video(5000, secs=900) for _ in range(6)]
        self.assertEqual({(v["format"], v["score"]) for v in outliers.score(videos, TODAY)}, {("short", 1), ("long", 1)})

    def test_new_videos_and_tiny_groups_are_left_out(self):
        self.assertEqual(outliers.score([video(100) for _ in range(5)], TODAY), [])
        self.assertEqual(len(outliers.score([video(100) for _ in range(6)] + [video(999, age=2)], TODAY)), 6)


    def run_main(self, text, key="k", answer=None):
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder, "channels.txt")
            path.write_text(text, encoding="utf-8-sig")
            out, err = io.StringIO(), io.StringIO()
            with mock.patch.dict(os.environ, YOUTUBE_API_KEY=key), mock.patch.object(sys, "argv", ["outliers", str(path)]), \
                    mock.patch.object(outliers, "channel_videos", side_effect=answer) as read, \
                    contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = outliers.main()
            return code, [call.args[0] for call in read.call_args_list], err.getvalue()

    def test_list_with_repeats_and_a_channel_that_times_out(self):
        code, read, errors = self.run_main("@a\n# note\n@A\n@b\n", answer=[TimeoutError("slow"), []])
        self.assertEqual((code, len(read), "slow" in errors), (1, 2, True))
        self.assertEqual(read[1], "@b")

    def test_key_is_never_shown(self):
        self.assertEqual(self.run_main("", key="secret\n")[0], 0)
        self.assertNotIn("secret", self.run_main("", key="secret\nx")[0])


class Leakscan(unittest.TestCase):
    # The samples are glued together here so that this file does not trip the scan.
    def names(self, text, words=()):
        return [what for _, what, _ in leakscan.scan_text(text, words)]

    def test_secrets(self):
        self.assertIn("Google API key", self.names("key = AI" + "za" + "x" * 35))
        self.assertIn("private key", self.names("-----BEGIN RSA " + "PRIVATE KEY-----"))
        self.assertIn("Anthropic key", self.names("sk-" + "ant-" + "a" * 30))
        self.assertIn("assigned secret", self.names("pass" + "word = '" + "a1" * 10 + "'"))
        self.assertIn("password in an address", self.names("postgres://me:" + "hunter22" + "@db.local/x"))

    def test_noise_in_a_picture_is_not_a_word_but_a_caption_is(self):
        what = lambda data: [level for level, _ in leakscan.scan_file("a.gif", "a.gif", data, ["zq7"])]
        self.assertEqual(what(b"\0\x91zq7\xfe\xff"), ["LOOK"])
        self.assertEqual(what(b"\0\x01made by zq7\x02\xff"), ["LOOK", "LEAK"])
        self.assertEqual(what(b"\0Author\0zq7\0\xff"), ["LOOK", "LEAK"])

    def test_a_name_in_real_metadata(self):
        for word, saved in (("zelda", "Zelda"), ("josé", "José"), ("zelda", "Zelda".encode("utf-16-le").decode("latin-1"))):
            image, info = io.BytesIO(), PngInfo()
            info.add_text("Author", saved) if saved != "José" else info.add_itxt("Author", saved)
            Image.new("RGB", (4, 4)).save(image, "PNG", pnginfo=info)
            self.assertIn("LEAK", [level for level, _ in leakscan.scan_file("a.png", "a.png", image.getvalue(), [word])], saved)

    def test_people(self):
        self.assertIn("e-mail", self.names("write to someone" + "@" + "mail.com"))
        self.assertEqual(self.names("a@example.com 1+me@users.noreply.github.com"), [])
        self.assertIn("home folder", self.names("C:" + r"\Users\someone\x"))
        self.assertIn("home folder", self.names("/ho" + "me/someone/x"))

    def test_private_words_and_masking(self):
        self.assertEqual(self.names("The Blue Teapot", ["blue teapot"]), ["private word"])
        secret = "gh" + "p_" + "a" * 36
        self.assertNotIn(secret, str(leakscan.scan_text(secret)))

    def test_ordinary_code_is_quiet(self):
        self.assertEqual(self.names('token = os.environ["YOUTUBE_API_KEY"]\nhttps://example.com:443/a'), [])

    def test_unquoted_and_vendor_formats(self):
        value = "a1B2" * 10
        for text in ("ELEVENLABS_API_" + "KEY=" + value, "pass" + "word: " + value, "aws_secret_access_" + "key = '" + value + "'",
                     '"xi-api-' + 'key": "' + "0a" * 16 + '"', "pass" + "word = 'hunter2!'", "pass" + "word='p@ss!w0rd#2026$xyz'",
                     "h" + "f_" + value, "gl" + "pat-" + value, "sk_" + "live_" + value, "np" + "m_" + "a1" * 18, "AS" + "IA" + "A1" * 8,
                     "S" + "G." + value + "." + value, "xa" + "pp-" + value, "hooks.slack" + ".com/services/T0/B0/x",
                     "discord" + ".com/api/webhooks/123/x", "123456789" + ":AA" + "x" * 33, "Authorization: Bea" + "rer " + value,
                     "-----BEGIN PGP " + "PRIVATE KEY BLOCK-----"):
            self.assertTrue(self.names(text), text)

    def test_false_alarms(self):
        for text in ("app.get('/home/page')", "fetch('/users/list')", "sk-learn-this-is-a-very-long-css-class-name-here", "icon@3x.webp",
                     "react@18.2.0.beta", 'next_page_token = "nextPageTokenFromApi"', "token: 'tokens/primary/color'", "API_KEY=$OTHER_KEY_1234567890",
                     "token = 'YOUR_TOKEN_GOES_HERE_1'", "C:/Program Files/Blender", 'token_uri="https://oauth2.example.com/token"'):
            self.assertEqual(self.names(text), [], text)
        self.assertEqual(self.names("write to someone" + "@" + "mail.com  # leakscan: ok"), [])

    def test_machine_paths(self):
        for text in ("/c/Us" + "ers/someone/x", "/mnt/c/Us" + "ers/someone/x"):
            self.assertIn("home folder", self.names(text))
        for text in ("E:" + r"\work\x", r"\\SERVER" + r"\share", "192.168" + ".0.12"):
            self.assertEqual([k for k, _ in leakscan.scan_file("a", "a", text.encode())], ["LOOK"], text)

    def test_files(self):
        levels = lambda name, data=b"x": [level for level, _ in leakscan.scan_file(name, name, data)]
        self.assertEqual(levels("a/.env"), ["LEAK"])
        self.assertEqual(levels(".env.example"), [])
        self.assertEqual(levels("a/client_secret_1.json"), ["LEAK"])
        self.assertEqual(levels("a/photo.JPG"), ["LOOK"])
        for name in ("tokens.py", "tokenizer.json", "token_colors.json"):
            self.assertEqual(levels(name), [], name)
        for name in ("token.json", ".npmrc", "prod.env", "application_default_credentials.json", "gcp-key.json", ".leakwords", "direction/DIRECTION.md"):
            self.assertEqual(levels(name), ["LEAK"], name)

    @contextlib.contextmanager
    def repository(self):
        script = str(pathlib.Path(leakscan.__file__).resolve())
        with tempfile.TemporaryDirectory() as folder:
            folder = pathlib.Path(folder)
            run = lambda *command, cwd=folder: subprocess.run(command, cwd=cwd, capture_output=True, text=True, encoding="utf-8")
            git = lambda *command: run("git", "-c", "user.name=x", "-c", "user.email=x@example.com", *command)
            git("init")
            yield folder, git, lambda *options, cwd=folder: run(sys.executable, script, *options, cwd=cwd)

    def test_private_words_from_any_folder_even_with_a_byte_order_mark(self):
        with self.repository() as (folder, git, scan):
            (folder / ".gitignore").write_text(".leakwords")
            (folder / ".leakwords").write_text("blue teapot\n", encoding="utf-8-sig")
            (folder / "a.txt").write_text("the blue teapot")
            (folder / "sub").mkdir()
            self.assertEqual((scan().returncode, scan(cwd=folder / "sub").returncode), (1, 1))

    def test_staged_text_counts_even_if_the_file_changed_later(self):
        with self.repository() as (folder, git, scan):
            (folder / "a.txt").write_text("gh" + "p_" + "a" * 36)
            git("add", ".")
            (folder / "a.txt").write_text("clean")
            self.assertEqual(scan().returncode, 1)

    def test_unknown_range_fails_with_a_message(self):
        with self.repository() as (folder, git, scan):
            result = scan("--history", "origin/main..HEAD")
            self.assertEqual((result.returncode, "FAIL" in result.stdout, "Traceback" in result.stderr), (2, True, False))

    def test_deleted_file_is_found_in_history(self):
        with self.repository() as (folder, git, scan):
            path = folder / "a.txt"
            path.write_text("gh" + "p_" + "a" * 36)
            git("add", "."), git("commit", "-m", "one")
            path.unlink()
            git("add", "."), git("commit", "-m", "two")
            self.assertEqual(scan().returncode, 0)
            result = scan("--history")
            self.assertEqual(result.returncode, 1)
            self.assertIn("GitHub token", result.stdout)


class Frames(unittest.TestCase):
    def check(self, *pictures, **options):
        with tempfile.TemporaryDirectory() as folder:
            paths = []
            for i, picture in enumerate(pictures):
                paths.append(pathlib.Path(folder, f"f_{i}.png"))
                Image.fromarray(picture.astype("uint8")).save(paths[-1])
            if paths:
                frames.sheet(paths, pathlib.Path(folder, "out", "sheet.png"))
            return frames.check(paths, **options)

    def test_frames(self):
        noise = np.random.default_rng(1).integers(0, 255, (90, 160, 3))
        self.assertEqual(self.check(noise, noise[::-1]), [])
        self.assertIn("identical", self.check(noise, noise)[0])
        self.assertEqual(self.check(noise, noise, allow_still=True), [])
        self.assertIn("black", self.check(noise * 0)[0])
        self.assertIn("empty", self.check(noise * 0 + 120)[0])
        self.assertEqual(self.check(), ["no frames found"])


if __name__ == "__main__":
    unittest.main()
