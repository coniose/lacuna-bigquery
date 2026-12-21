"""Looks for things that should not be public, before you push.

    python harness/tools/leakscan.py                              files git would publish
    python harness/tools/leakscan.py --history                    plus every commit in the repository
    python harness/tools/leakscan.py --history origin/main..HEAD  plus only the commits you are about to push

LEAK  a key, a token, a private file, an e-mail, a home folder or one of your own private words. Exit code 1.
LOOK  a picture or binary file, which the scan cannot read, or a path or address of your own machine.
      Open it and decide.

Put your own private words, one per line, in `.leakwords`. Git ignores that file. If a line is
a false alarm, write `leakscan: ok` in it, so that the exception is visible to everyone. A clean result means
that these patterns found nothing. It does not prove that nothing is there.
"""
import argparse
import os
import pathlib
import re
import subprocess
import sys

PATTERNS = {
    "private key": r"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY(?: BLOCK)?-----",
    "Google API key": r"\bAIza[\w-]{35}",
    "Google OAuth secret": r"\bGOCSPX-[\w-]{20,}",
    "Google token": r"\bya29\.[\w-]{20,}|\b1//0[\w-]{20,}",
    "Anthropic key": r"\bsk-ant-[\w-]{20,}",
    "OpenAI-style key": r"\bsk-(?!ant-)(?=[\w-]*\d)[\w-]{32,}",
    "ElevenLabs-style key": r"\bsk_[0-9a-f]{40,}",
    "Stripe key": r"\b[sr]k_(?:live|test)_\w{16,}",
    "GitHub token": r"\bgh[pousr]_\w{30,}|\bgithub_pat_\w{30,}",
    "GitLab token": r"\bglpat-[\w-]{20,}",
    "Hugging Face token": r"\bhf_[A-Za-z0-9]{30,}",
    "npm token": r"\bnpm_[A-Za-z0-9]{36}",
    "AWS key": r"\bA(?:KI|SI)A[0-9A-Z]{16}\b",
    "SendGrid key": r"\bSG\.[\w-]{16,}\.[\w-]{16,}",
    "Slack token": r"\bxox[abprs]-[\w-]{10,}|\bxapp-[\w-]{10,}",
    "webhook": r"hooks\.slack\.com/(?:services|workflows)/\w+|discord(?:app)?\.com/api/webhooks/\d+",
    "Telegram token": r"\b\d{8,10}:AA[\w-]{33}",
    "web token": r"\beyJ[\w-]{10,}\.eyJ[\w-]{10,}\.[\w-]{10,}",
    "bearer token": r"(?i)\bbearer\s+(?=[\w.~+/-]*\d)[\w.~+/-]{20,}",
    "password in an address": r"\b[a-z][a-z0-9+.-]*://[^\s/:@{}<>$]+:[^\s/@{}<>$]{3,}@",
    "home folder": r"(?i:\b[a-z]:[\\/]+|(?<![\w.])(?:/mnt)?/[a-z]/)(?i:users)[\\/]+(?!(?i:public)\b|<)[\w.-]+"
                   r"|(?<![\w.])/(?:home|Users)/(?!<)[\w.-]+/",
    "e-mail": r"\b[\w.+-]+@(?!\d+\.)(?:[\w-]+\.)+(?!(?:png|jpe?g|webp|gif|svg|js|css)\b)[A-Za-z]{2,}\b",
}
# Worth a look, but often harmless.
HINTS = {
    "machine path": r"(?i)\b[a-z]:[\\/]+(?!users\b|program files|[\\/])[\w.-]{2,}|(?<![\\\w])\\\\[\w.-]+\\[\w$.-]+",
    "local network address": r"\b(?:192\.168|10\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b",
}
PATTERNS = {name: re.compile(pattern) for name, pattern in {**PATTERNS, **HINTS}.items()}
ASSIGNED = re.compile(r"""(?ix) (?P<name> (?:api|access|private|secret|auth|account|client)[\w-]{0,20}key | secret | passw(?:or)?d | pwd | token)
    \w{0,20} ["']? \s* [:=] \s* (?: (?P<quote>["']) (?P<quoted>[^"'\s]{6,}) (?P=quote) | (?P<bare>[^\s"'#,;()\[\]{}]{8,}) \s* $ )""")
PLACEHOLDER = re.compile(r"(?i)^(?:[$<{%]|https?://|os\.|process\.|env\b|your|xxx|\.\.\.)")
PUBLIC_EMAIL = re.compile(r"(?i)noreply|@(?:[\w-]+\.)*example\.(?:com|org|net)$|^git@")
PRIVATE_FILE = re.compile(
    r"(?i)(?:^|/)(?:(?!\.env\.(?:example|sample|template)$)(?:[^/]*\.env|\.env\.[^/]*)|client_secret[^/]*\.json"
    r"|token(?:[_-](?!colou?rs)[^/]*)?\.(?:json|pickle)|[^/]*credentials[^/]*\.json|service[-_]?account[^/]*\.json"
    r"|[^/]*[._-]key\.json|id_(?:rsa|ed25519|ecdsa)|[^/]*\.(?:pem|p12|pfx|key)|\.netrc|\.npmrc|\.pypirc|cookies\.txt"
    r"|\.leakwords|\.desk\.json)$|^direction/")
PICTURE = re.compile(r"(?i)\.(?:png|jpe?g|gif|webp|bmp|tiff?|psd|blend\d*|mp4|mov|webm|mp3|wav|zip|pdf)$")
LEGIBLE = re.compile(rb"(?:[\x20-\x7e]|[\xc2-\xdf][\x80-\xbf]|[\xe0-\xef][\x80-\xbf]{2}){8,}")  # shorter runs in a picture are mostly noise
REVIEWED = "leakscan: ok"


def masked(text):
    return text if len(text) < 9 else f"{text[:4]}…{text[-2:]} ({len(text)} characters)"


def assigned(line):
    """Values given to something called a password, key, secret or token."""
    for match in ASSIGNED.finditer(line):
        value, password = match["quoted"] or match["bare"], match["name"].lower().startswith("p") and "key" not in match["name"].lower()
        odd = re.search(r"\d", value) or password and re.search(r"[^\w./-]", value)
        if odd and (password or len(value) >= 16) and not PLACEHOLDER.search(value):
            yield value


def scan_text(text, words=()):
    """[(line number, what, masked excerpt)] for everything suspicious in the text."""
    found = []
    for number, line in enumerate(text.splitlines(), 1):
        if REVIEWED in line:
            continue
        for name, pattern in PATTERNS.items():
            for match in pattern.finditer(line):
                if name != "e-mail" or not PUBLIC_EMAIL.search(match.group()):
                    found.append((number, name, masked(match.group())))
        found += [(number, "assigned secret", masked(value)) for value in assigned(line)]
        lower = line.casefold()
        found += [(number, "private word", masked(word)) for word in words if word.casefold() in lower]
    return found


def level(what):
    return "LOOK" if what in HINTS else "LEAK"


def hidden(data, words):
    """Private words in the bytes of a picture or video. Noise spells short words by accident, so those must stand alone."""
    text = data.decode("utf-8", "replace").casefold() + "\n" + data[::2].decode("latin-1").casefold() + "\n" + data[1::2].decode("latin-1").casefold()
    for word in map(str.casefold, words):
        if word in text if len(word.encode()) > 4 else re.search(rf"(?:^|[\x00-\x1f]){re.escape(word)}(?:$|[\x00-\x1f])", text):
            yield word


def scan_file(where, name, data, words=()):
    """('LEAK' or 'LOOK', message) for one file, given its path and its bytes."""
    found = []
    if PRIVATE_FILE.search(name):
        found.append(("LEAK", f"{where}: this kind of file is private"))
    found += [(level(what), f"{where}: {what} in the file name") for _, what, _ in scan_text(name, words)]
    if PICTURE.search(name) or b"\0" in data[:8000]:
        found.append(("LOOK", f"{where}: open it and look"))
        found += [("LEAK", f"{where}: private word inside: {masked(word)}") for word in hidden(data, words)]
        data = b"\n".join(LEGIBLE.findall(data))
    text = data.decode("utf-8", "replace")
    return found + [(level(what), f"{where}:{line}: {what}: {excerpt}") for line, what, excerpt in scan_text(text, words)]


def git(*command, stdin=None):
    return subprocess.run(["git", *command], input=stdin, capture_output=True, check=True).stdout


def tree(words):
    found = []
    for raw in git("ls-files", "-z", "--cached", "--others", "--exclude-standard").split(b"\0"):
        name = raw.decode("utf-8", "replace")
        if name and pathlib.Path(name).is_file():
            found += scan_file(name, name, pathlib.Path(name).read_bytes(), words)
    for raw in git("diff", "--name-only", "-z").split(b"\0"):  # staged one way, already different on disk
        name = raw.decode("utf-8", "replace")
        if name:
            found += scan_file(f"staged {name}", name, git("show", f":{name}"), words)
    return found


def history(span, words):
    found = []
    log = git("log", span, "--format=%H%x1f%ae%x1f%ce%x1f%an %cn %B%x1e").decode("utf-8", "replace")
    for commit in filter(str.strip, log.split("\x1e")):
        sha, author, committer, words_used = commit.strip().split("\x1f", 3)
        for text, where in ((author, "author"), (committer, "committer"), (words_used, "message")):
            advice = " (it becomes public; GitHub gives you a noreply address to use instead)" if "@" in text and where != "message" else ""
            found += [(level(what), f"commit {sha[:7]} {where}: {what}: {excerpt}{advice}") for _, what, excerpt in scan_text(text, words)]
    names = {}
    for line in git("rev-list", "--objects", span).decode("utf-8", "replace").splitlines():
        sha, _, name = line.partition(" ")
        if name:
            names.setdefault(sha, name)
    if not names:
        return found
    data, at = git("cat-file", "--batch", stdin="\n".join(names).encode()), 0
    while at < len(data):  # each object is "<sha> <type> <size>\n<bytes>\n"
        end = data.index(b"\n", at)
        sha, kind, size = data[at:end].decode().split()
        body, at = data[end + 1:end + 1 + int(size)], end + 2 + int(size)
        if kind == "blob":
            found += scan_file(f"history {sha[:7]} {names[sha]}", names[sha], body, words)
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--history", nargs="?", const="--all", metavar="RANGE", help="also scan commits (default: all)")
    options = parser.parse_args()
    try:
        return report(options.history)
    except subprocess.CalledProcessError as error:
        print("git said:", error.stderr.decode("utf-8", "replace").strip())
        print("LEAKSCAN FAIL (the scan did not finish)")
        return 2


def report(span):
    os.chdir(git("rev-parse", "--show-toplevel").decode().strip())  # same result from any folder
    file = pathlib.Path(".leakwords")
    lines = file.read_text(encoding="utf-8-sig").splitlines() if file.is_file() else []
    words = [line.strip() for line in lines if line.strip() and not line.startswith("#")]
    found = tree(words) + (history(span, words) if span else [])
    for kind in ("LEAK", "LOOK"):
        for message in dict.fromkeys(m for k, m in found if k == kind):
            print(kind, message)
    leaks = any(k == "LEAK" for k, _ in found)
    print("LEAKSCAN", "FAIL" if leaks else "PASS", f"({len(words)} private words loaded)")
    return 1 if leaks else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
