"""Fetch the videos named in site/src/videos.json into site/video/, and check every checksum.

    python3 site/get_videos.py

They are too big for git, so they are attached to the GitHub release "site-videos" as <name>.<first 12 of sha256>.mp4.
Needs the GitHub command line tool, signed in to an account that can read the repository. A video already here is left
alone; one that differs from the recorded version stops the script, because it may be newer work.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = os.environ.get("GITHUB_REPOSITORY", "eyeHearLLC/BealeCipher")


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


todo = []
for name, v in json.loads((HERE / "src/videos.json").read_text())["videos"].items():
    dest = HERE / name.lstrip("/")
    if not dest.exists():
        todo.append((dest, v["sha256"]))
    elif sha(dest) != v["sha256"]:
        sys.exit(f"{dest.name} is here but is not the recorded version; move it away first if you want the recorded one")
with tempfile.TemporaryDirectory() as tmp:
    names = [f"{d.stem}.{h[:12]}.mp4" for d, h in todo]
    if names:
        subprocess.run(["gh", "release", "download", "site-videos", "--repo", REPO, "--dir", tmp, *(x for n in names for x in ("--pattern", n))], check=True)
    for (dest, want), n in zip(todo, names):
        got = Path(tmp) / n
        if sha(got) != want:
            sys.exit(f"{n}: wrong checksum")
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(got, dest)
print(f"{len(todo)} videos fetched, checksums right")
