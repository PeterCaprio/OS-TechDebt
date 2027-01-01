"""Read a git clone once and write who wrote and reviewed what to SQLite."""
import sqlite3
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from attention.parse import is_ai_tagged, is_bot, reviewers
from attention.people import merge
from attention.settings import YEARS, in_scope

_SCHEMA = """
create table commits(pos integer primary key, sha text, day text, ai int, bot int, nfiles int);
create table touches(pos int, file int);
create table roles(pos int, person int, role text);
create table people(id integer primary key, name text);
create table snapshots(year int, sha text, pos int);
create table snapshot_files(year int, file int, path text, lines int);
"""


def _git(repo: Path, *args: str, stdin: bytes | None = None) -> bytes:
    return subprocess.run(["git", "-C", str(repo), *args], input=stdin, check=True,
                          stdout=subprocess.PIPE).stdout


def _commits(repo: Path):
    """Yield (sha, parents, day, name, email, message, changes), oldest first."""
    fmt = "%x01%H%x02%P%x02%ct%x02%aN%x02%aE%x02%B%x03"
    raw = _git(repo, "log", "--reverse", "--topo-order", "-M", "-l5000", "--name-status", "-z",
               f"--format={fmt}", "HEAD").decode("utf-8", "replace")
    for chunk in raw.split("\x01")[1:]:
        head, _, tail = chunk.partition("\x03")
        sha, parents, when, name, email, message = head.split("\x02", 5)
        fields = [f for f in tail.replace("\0\n", "\0").strip("\0\n").split("\0") if f]
        changes, i = [], 0
        while i < len(fields):
            status = fields[i].strip()[0]
            size = 3 if status in "RC" else 2
            changes.append((status, *fields[i + 1:i + size]))
            i += size
        day = datetime.fromtimestamp(int(when), timezone.utc).strftime("%Y-%m-%d")
        yield sha, parents.split(), day, name, email, message, changes


def _mailmapped(repo: Path, pairs: list[tuple[str, str]]) -> dict[tuple[str, str], tuple[str, str]]:
    known = [p for p in dict.fromkeys(pairs) if p[1]]
    if not known:
        return {}
    lines = "".join(f"{n} <{e}>\n" for n, e in known).encode()
    out = _git(repo, "check-mailmap", "--stdin", stdin=lines).decode("utf-8", "replace").splitlines()
    result = {}
    for pair, line in zip(known, out, strict=True):
        name, _, email = line.rpartition("<")
        result[pair] = (name.strip(), email.rstrip(">"))
    return result


def _line_counts(repo: Path, blobs: list[str]) -> dict[str, int]:
    out = _git(repo, "cat-file", "--batch", stdin="".join(b + "\n" for b in blobs).encode())
    counts, at = {}, 0
    for blob in blobs:
        end = out.index(b"\n", at)
        size = int(out[at:end].split()[2])
        body = out[end + 1:end + 1 + size]
        counts[blob] = body.count(b"\n") + (bool(body) and not body.endswith(b"\n"))
        at = end + 1 + size + 1
    return counts


def _track(ids: dict[str, int], changes: list[tuple], fresh) -> list[int]:
    """Update the path-to-file table for one commit and return the files it touched."""
    # Renames go first and together, so that two files can swap names.
    moved = {c[2]: ids.pop(c[1], None) for c in changes if c[0] == "R"}
    for new, file in moved.items():
        ids[new] = fresh() if file is None else file
    touched = []
    for change in changes:
        path = change[-1]
        if path not in ids:
            ids[path] = fresh()
        # A deleted path stays in the table, so a restored file keeps its history.
        touched.append(ids[path])
    return touched


def collect(repo: Path, db: Path, years: list[int]) -> None:
    db.parent.mkdir(parents=True, exist_ok=True)
    db.unlink(missing_ok=True)
    wanted: dict[str, list[int]] = {}
    for year in years:
        sha = _git(repo, "rev-list", "-1", "--first-parent", f"--before={year}-12-31T23:59:59Z", "HEAD").decode().strip()
        if sha:
            wanted.setdefault(sha, []).append(year)

    ids: dict[str, int] = {}
    counter = iter(range(1, 1 << 62))
    commits, touches, credits, snapshots = [], [], [], []
    for pos, (sha, parents, day, name, email, message, changes) in enumerate(_commits(repo)):
        if len(parents) < 2:
            bot, ai = is_bot(name, email), is_ai_tagged(message)
            commits.append((pos, sha, day, ai, bot, len(changes)))
            touches += [(pos, f) for f in set(_track(ids, changes, lambda: next(counter)))]
            if not bot:
                credits.append((pos, (name, email), "prompted" if ai else "wrote"))
            credits += [(pos, r, "signed_off") for r in reviewers(message) if not is_bot(*r)]
        for year in wanted.get(sha, []):
            snapshots.append((year, sha, pos, dict(ids)))

    mapped = _mailmapped(repo, [who for _, who, _ in credits])
    people = merge([mapped.get(who, who) for _, who, _ in credits])
    names: dict[int, str] = {}
    roles: dict[tuple[int, int], str] = {}
    for pos, who, role in credits:  # the author comes first, so self-review adds nothing
        who = mapped.get(who, who)
        names.setdefault(people[who], who[0])
        roles.setdefault((pos, people[who]), role)

    files, keep = [], set()
    for year, sha, _, table in snapshots:
        entries = []
        for entry in _git(repo, "ls-tree", "-r", "-z", sha).decode("utf-8", "replace").split("\0"):
            meta, _, path = entry.partition("\t")
            if path and in_scope(path) and meta.split()[1] == "blob":
                entries.append((path, meta.split()[2]))
        lines = _line_counts(repo, sorted({blob for _, blob in entries}))
        for path, blob in entries:
            file = table.get(path) or next(counter)
            keep.add(file)
            files.append((year, file, path, lines[blob]))

    con = sqlite3.connect(db)
    with con:
        con.executescript(_SCHEMA)
        con.executemany("insert into commits values(?,?,?,?,?,?)", commits)
        con.executemany("insert into touches values(?,?)", [t for t in touches if t[1] in keep])
        con.executemany("insert into roles values(?,?,?)", [(p, who, role) for (p, who), role in roles.items()])
        con.executemany("insert into people values(?,?)", names.items())
        con.executemany("insert into snapshots values(?,?,?)", [s[:3] for s in snapshots])
        con.executemany("insert into snapshot_files values(?,?,?,?)", files)
    con.close()


if __name__ == "__main__":
    collect(Path(sys.argv[1]), Path(sys.argv[2]), YEARS)
