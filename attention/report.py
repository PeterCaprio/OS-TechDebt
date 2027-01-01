"""Write the yearly summary and the sensitivity table."""
import csv
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import median

from attention.score import CATEGORIES, load, score
from attention.settings import CORE, MAX_FILES, SKIP, WINDOWS

SWEEP_LIMITS = (10, 30, 100)
DEFAULT = (730, MAX_FILES, True)
_evidence = None


def _start(db: Path) -> None:
    global _evidence
    _evidence = load(db)


def _rows(job: tuple) -> list[dict]:
    year, window, limit, reviewers = job
    files = score(_evidence, year, window, reviewers, limit)
    rows = []
    for scope in ("core", "core+tests"):
        mine = files if scope != "core" else [f for f in files if CORE.match(f.path)]
        share = {c: sum(f.category == c for f in mine) / (len(mine) or 1) for c in CATEGORIES}
        lines = sum(f.lines for f in mine)
        rows.append({
            "scope": scope, "year": year, "window_days": window, "max_files": limit,
            "reviewers": "yes" if reviewers else "no", "files": len(mine), "lines": lines,
            **{c: f"{s:.4f}" for c, s in share.items()},
            "nobody": f"{sum(share[c] for c in CATEGORIES[2:]):.4f}",
            "nobody_by_lines": f"{sum(f.lines for f in mine if f.category in CATEGORIES[2:]) / (lines or 1):.4f}",
            "median_people": median([f.writers + f.signers for f in mine] or [0]),
            "ai_changed": f"{sum(f.ai_changes > 0 for f in mine) / (len(mine) or 1):.4f}",
        })
    return rows


def write_tables(db: Path, out_dir: Path) -> None:
    years = sorted(load(db).snapshots)
    jobs = [(y, w, limit, r) for y in years for w in WINDOWS.values() if (y, w) not in SKIP
            for limit in SWEEP_LIMITS for r in (True, False)]
    with ProcessPoolExecutor(initializer=_start, initargs=(db,)) as pool:
        rows = sorted((row for group in pool.map(_rows, jobs, chunksize=6) for row in group),
                      key=lambda r: (r["scope"], r["year"], r["window_days"], r["max_files"], r["reviewers"]))
    default = [r for r in rows if (r["window_days"], r["max_files"], r["reviewers"] == "yes") == DEFAULT]
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, table in (("summary", default), ("sensitivity", rows)):
        with (out_dir / f"node-{name}.csv").open("w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(table[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(table)


if __name__ == "__main__":
    write_tables(Path(sys.argv[1]), Path(sys.argv[2]))
