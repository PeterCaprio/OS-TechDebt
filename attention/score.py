"""Turn the evidence into one attention category per file."""
import sqlite3
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from attention.settings import ACTIVE_DAYS, ACTIVE_MIN, KNOWN_MIN, MAX_FILES

CATEGORIES = ("known", "thin", "forgotten", "unvouched")


@dataclass
class Evidence:
    commits: dict[int, tuple]  # position -> (sha, day, ai, number of files)
    people: dict[int, list[tuple[int, str]]]  # position -> [(person, role)]
    history: dict[int, list[int]]  # file -> positions, oldest first
    snapshots: dict[int, int]  # year -> position
    files: dict[int, list[tuple[int, str, int]]]  # year -> [(file, path, lines)]


@dataclass
class FileScore:
    path: str
    lines: int
    category: str
    writers: int
    signers: int
    ai_changes: int
    last_human_day: str | None
    recent: list[str]


def load(db: Path) -> Evidence:
    con = sqlite3.connect(db)
    commits = {pos: rest for pos, *rest in con.execute("select pos, sha, day, ai, nfiles from commits")}
    people, history, files = defaultdict(list), defaultdict(list), defaultdict(list)
    for pos, person, role in con.execute("select pos, person, role from roles"):
        people[pos].append((person, role))
    for pos, file in con.execute("select pos, file from touches order by pos"):
        history[file].append(pos)
    for year, file, path, lines in con.execute("select year, file, path, lines from snapshot_files order by path"):
        files[year].append((file, path, lines))
    snapshots = dict(con.execute("select year, pos from snapshots"))
    con.close()
    return Evidence(commits, people, history, snapshots, files)


def _active(ev: Evidence, last: int, end: date) -> set[int]:
    """People around at the snapshot, whatever they worked on and however they made it."""
    start = str(end - timedelta(days=ACTIVE_DAYS))
    seen = Counter(person for pos, (_, day, *_) in ev.commits.items() if pos <= last and day >= start
                   for person, _ in ev.people.get(pos, ()))
    return {person for person, count in seen.items() if count >= ACTIVE_MIN}


def score(ev: Evidence, year: int, window: int, reviewers: bool = True,
          max_files: int = MAX_FILES) -> list[FileScore]:
    last, end = ev.snapshots[year], date(year, 12, 31)
    start = str(end - timedelta(days=window))
    active = _active(ev, last, end)
    roles = {"wrote", "signed_off"} if reviewers else {"wrote"}
    result = []
    for file, path, lines in ev.files[year]:
        past = [p for p in ev.history[file] if p <= last]
        # The commit that created a file always counts: large ones are often new features.
        counted = [p for p in past if p == past[0] or ev.commits[p][3] <= max_files]
        writers, signers, ai_changes, last_human = set(), set(), 0, None
        for pos in counted:
            _, day, ai, _ = ev.commits[pos]
            vouching = [(who, role) for who, role in ev.people.get(pos, ()) if role in roles]
            if vouching:
                last_human = max(day, last_human or day)
            if day >= start:
                ai_changes += ai
                for who, role in vouching:
                    if who in active:
                        (writers if role == "wrote" else signers).add(who)
        signers -= writers
        people = len(writers) + len(signers)
        if people:
            category = "known" if people >= KNOWN_MIN else "thin"
        else:
            category = "forgotten" if last_human else "unvouched"
        recent = [ev.commits[p][0] for p in reversed(counted[-5:])]
        result.append(FileScore(path, lines, category, len(writers), len(signers), ai_changes, last_human, recent))
    return result
