import os
import subprocess
from pathlib import Path

import pytest


class Repo:
    """A small git repository with fixed authors and dates."""

    def __init__(self, path: Path):
        self.path = path
        self.git("init", "-q", "-b", "main")

    def git(self, *args, **env):
        base = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull,
                "GIT_COMMITTER_NAME": "Lander", "GIT_COMMITTER_EMAIL": "lander@x.org"}
        return subprocess.run(["git", "-C", str(self.path), *args], check=True, text=True,
                              capture_output=True, env={**os.environ, **base, **env}).stdout.strip()

    def commit(self, day, files, author="Ann", reviewers=(), trailer="", move=None):
        """files maps a path to its text, or to None to delete it. move maps old to new."""
        for old, new in (move or {}).items():
            (self.path / new).parent.mkdir(parents=True, exist_ok=True)
            self.git("mv", old, new)
        for name, text in files.items():
            target = self.path / name
            if text is None:
                target.unlink()
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(text)
        self.git("add", "-A")
        lines = [f"Reviewed-By: {r} <{r.lower()}@x.org>" for r in reviewers]
        message = "change\n\n" + "\n".join(lines + ([trailer] if trailer else []))
        when = f"{day}T12:00:00Z"
        self.git("commit", "-q", "--allow-empty", "-m", message,
                 GIT_AUTHOR_NAME=author, GIT_AUTHOR_EMAIL=f"{author.lower()}@x.org",
                 GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when)
        return self.git("rev-parse", "HEAD")


@pytest.fixture
def repo(tmp_path):
    path = tmp_path / "repo"
    path.mkdir()
    return Repo(path)


def text(seed, lines=20):
    return "".join(f"{seed} line {n}\n" for n in range(lines))
