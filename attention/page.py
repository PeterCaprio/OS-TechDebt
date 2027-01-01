"""Build the attention map as one self-contained HTML page."""
import base64
import gzip
import json
import sys
from pathlib import Path

from attention.score import CATEGORIES, load, score
from attention.settings import ACTIVE_DAYS, ACTIVE_MIN, CORE, KNOWN_MIN, MAX_FILES, SKIP, WINDOWS

_SHA = 12


def _pack(db: Path, project: str, repo_url: str) -> dict:
    ev = load(db)
    paths: dict[str, int] = {}
    shas: dict[str, int] = {}
    years = {}
    for year in sorted(ev.snapshots):
        runs = [(score(ev, year, days, True), score(ev, year, days, False)) for days in WINDOWS.values()]
        rows = []
        for n, first in enumerate(runs[0][0]):
            codes, counts = "", []
            for with_reviewers, writers_only in runs:
                a, b = with_reviewers[n], writers_only[n]
                codes += f"{CATEGORIES.index(a.category)}{CATEGORIES.index(b.category)}"
                counts += [a.writers, a.signers, a.ai_changes]
            rows.append([paths.setdefault(first.path, len(paths)), first.lines, codes, counts,
                         first.last_human_day, runs[0][1][n].last_human_day,
                         [shas.setdefault(s[:_SHA], len(shas)) for s in first.recent]])
        years[year] = rows
    return {
        "project": project, "repo": repo_url, "years": years, "paths": list(paths), "shas": list(shas),
        "windows": list(WINDOWS), "core": CORE.pattern,
        "skip": [[y, next(k for k, v in WINDOWS.items() if v == d)] for y, d in sorted(SKIP)],
        "rules": {"maxFiles": MAX_FILES, "activeDays": ACTIVE_DAYS, "activeMin": ACTIVE_MIN, "knownMin": KNOWN_MIN},
    }


def build(db: Path, out: Path, project: str, repo_url: str) -> None:
    data = json.dumps(_pack(db, project, repo_url), separators=(",", ":")).encode()
    packed = base64.b64encode(gzip.compress(data, 9, mtime=0)).decode()
    template = (Path(__file__).parent / "page.html").read_text(encoding="utf-8")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(template.replace("{{PROJECT}}", project).replace("{{DATA}}", packed), encoding="utf-8")


if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]), "Node.js", "https://github.com/nodejs/node")
