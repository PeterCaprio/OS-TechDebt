import sqlite3

import pytest

from attention.collect import collect
from tests.conftest import text

AI = "Assisted-by: Codex"


@pytest.fixture
def gather(repo, tmp_path):
    def run(years=(2020,)):
        db = tmp_path / "e.sqlite"
        collect(repo.path, db, list(years))
        return sqlite3.connect(db)
    return run


def file_id(con, path, year=2020):
    return con.execute("select file from snapshot_files where path=? and year=?", (path, year)).fetchone()[0]


def changes(con, path, year=2020):
    return con.execute("select count(*) from touches where file=?", (file_id(con, path, year),)).fetchone()[0]


def roles(con):
    return sorted(con.execute("select p.name, r.role from roles r join people p on p.id=r.person"))


def test_renamed_file_keeps_its_history(repo, gather):
    repo.commit("2020-01-01", {"lib/a.js": text("a")})
    repo.commit("2020-02-01", {}, move={"lib/a.js": "lib/b.js"})
    assert changes(gather(), "lib/b.js") == 2


def test_rename_inside_a_sweep_keeps_its_history(repo, gather):
    files = {f"lib/old{n}.js": text(n) for n in range(40)}
    repo.commit("2020-01-01", files)
    repo.commit("2020-02-01", {}, move={f: f.replace("old", "new") for f in files})
    con = gather()
    assert changes(con, "lib/new7.js") == 2
    assert con.execute("select nfiles from commits").fetchall() == [(40,), (40,)]


def test_restored_file_keeps_its_history(repo, gather):
    repo.commit("2020-01-01", {"lib/a.js": text("a"), "lib/keep.js": "k\n"})
    repo.commit("2020-02-01", {"lib/a.js": None})
    repo.commit("2020-03-01", {"lib/a.js": text("a")})
    assert changes(gather(), "lib/a.js") == 3


def test_new_file_on_a_reused_path_starts_fresh(repo, gather):
    repo.commit("2020-01-01", {"lib/a.js": text("a")})
    repo.commit("2020-02-01", {}, move={"lib/a.js": "lib/b.js"})
    repo.commit("2020-03-01", {"lib/a.js": text("different")})
    con = gather()
    assert changes(con, "lib/a.js") == 1
    assert changes(con, "lib/b.js") == 2


def test_file_moved_into_scope_brings_its_history(repo, gather):
    repo.commit("2020-01-01", {"tools/a.js": text("a")})
    repo.commit("2020-02-01", {}, move={"tools/a.js": "lib/a.js"})
    assert changes(gather(), "lib/a.js") == 2


def test_unusual_file_names(repo, gather):
    repo.commit("2020-01-01", {"lib/é a.js": "1\n2\n3\n"})
    con = gather()
    assert changes(con, "lib/é a.js") == 1
    assert con.execute("select lines from snapshot_files").fetchall() == [(3,)]


def test_out_of_scope_files_are_left_out(repo, gather):
    repo.commit("2020-01-01", {"deps/a.js": "1\n", "lib/a.js": "1\n"})
    assert gather().execute("select path from snapshot_files").fetchall() == [("lib/a.js",)]


def test_author_and_reviewers_get_roles(repo, gather):
    repo.commit("2020-01-01", {"lib/a.js": "1\n"}, author="Ann", reviewers=["Bo", "Ann"])
    assert roles(gather()) == [("Ann", "wrote"), ("Bo", "signed_off")]


def test_author_of_an_ai_tagged_change_only_prompted_it(repo, gather):
    repo.commit("2020-01-01", {"lib/a.js": "1\n"}, author="Ann", reviewers=["Bo"], trailer=AI)
    con = gather()
    assert roles(con) == [("Ann", "prompted"), ("Bo", "signed_off")]
    assert con.execute("select ai from commits").fetchall() == [(1,)]


def test_bots_get_no_role(repo, gather):
    repo.commit("2020-01-01", {"lib/a.js": "1\n"}, author="Deploy-Bot", reviewers=["Helper-Bot"])
    con = gather()
    assert roles(con) == []
    assert con.execute("select bot from commits").fetchall() == [(1,)]


def test_mailmap_joins_a_reviewer_to_an_author(repo, gather):
    repo.commit("2020-01-01", {".mailmap": "Ann <ann@x.org> Annie <annie@x.org>\n", "lib/a.js": "1\n"}, author="Ann")
    repo.commit("2020-01-02", {"lib/a.js": "2\n"}, author="Bo", reviewers=["Annie"])
    con = gather()
    assert con.execute("select count(distinct person) from roles").fetchone()[0] == 2


def test_merge_commits_add_no_evidence(repo, gather):
    repo.commit("2020-01-01", {"lib/a.js": "1\n"})
    repo.git("checkout", "-q", "-b", "side")
    repo.commit("2020-01-02", {"lib/b.js": "1\n"}, author="Bo")
    repo.git("checkout", "-q", "main")
    repo.commit("2020-01-03", {"lib/c.js": "1\n"})
    when = "2020-01-04T12:00:00Z"
    repo.git("merge", "-q", "--no-ff", "-m", "merge", "side", GIT_AUTHOR_NAME="M", GIT_AUTHOR_EMAIL="m@x.org",
             GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when)
    con = gather()
    assert con.execute("select count(*) from commits").fetchone()[0] == 3
    assert con.execute("select count(*) from snapshot_files").fetchone()[0] == 3


def test_snapshot_ignores_later_commits(repo, gather):
    repo.commit("2020-06-01", {"lib/a.js": text("a")})
    repo.commit("2021-06-01", {"lib/b.js": text("b")}, move={"lib/a.js": "lib/z.js"})
    con = gather((2019, 2020, 2021))
    assert con.execute("select year, path from snapshot_files order by 1, 2").fetchall() == [
        (2020, "lib/a.js"), (2021, "lib/b.js"), (2021, "lib/z.js")]
    assert file_id(con, "lib/a.js", 2020) == file_id(con, "lib/z.js", 2021)
