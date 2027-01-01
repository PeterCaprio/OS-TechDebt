import pytest

from attention.collect import collect
from attention.score import load, score
from tests.conftest import text

AI = "Assisted-by: Codex"


@pytest.fixture
def scored(repo, tmp_path):
    """Score the repo at the end of 2020, after keeping the named people active."""
    def run(active=("Ann", "Bo", "Cy"), window=365, **options):
        for person in active:
            for n in range(3):
                repo.commit("2020-12-01", {f"docs/{person}{n}.txt": "x\n"}, author=person)
        collect(repo.path, tmp_path / "e.sqlite", [2020])
        return {s.path: s for s in score(load(tmp_path / "e.sqlite"), 2020, window, **options)}
    return run


def test_three_people_make_a_file_known(repo, scored):
    repo.commit("2020-06-01", {"lib/a.js": "1\n"}, author="Ann", reviewers=["Bo", "Cy"])
    got = scored()["lib/a.js"]
    assert (got.category, got.writers, got.signers, got.lines) == ("known", 1, 2, 1)


def test_two_people_make_a_file_thin(repo, scored):
    repo.commit("2020-06-01", {"lib/a.js": "1\n"}, author="Ann", reviewers=["Bo"])
    assert scored()["lib/a.js"].category == "thin"


def test_a_writer_who_also_reviewed_is_counted_once(repo, scored):
    repo.commit("2020-06-01", {"lib/a.js": "1\n"}, author="Ann", reviewers=["Bo"])
    repo.commit("2020-06-02", {"lib/a.js": "2\n"}, author="Bo", reviewers=["Ann"])
    got = scored()["lib/a.js"]
    assert (got.writers, got.signers, got.category) == (2, 0, "thin")


def test_change_outside_the_window_is_forgotten(repo, scored):
    repo.commit("2018-06-01", {"lib/a.js": "1\n"}, author="Ann")
    got = scored()["lib/a.js"]
    assert (got.category, got.last_human_day) == ("forgotten", "2018-06-01")


def test_a_wider_window_reaches_the_same_change(repo, scored):
    repo.commit("2018-06-01", {"lib/a.js": "1\n"}, author="Ann")
    assert scored(window=1826)["lib/a.js"].category == "thin"


def test_file_whose_people_left_is_forgotten(repo, scored):
    repo.commit("2020-06-01", {"lib/a.js": "1\n"}, author="Zed")
    assert scored()["lib/a.js"].category == "forgotten"


def test_ai_change_without_a_reviewer_is_unvouched(repo, scored):
    repo.commit("2020-06-01", {"lib/a.js": "1\n"}, author="Ann", trailer=AI)
    got = scored()["lib/a.js"]
    assert (got.category, got.ai_changes, got.last_human_day) == ("unvouched", 1, None)


def test_bot_change_without_a_reviewer_is_unvouched(repo, scored):
    repo.commit("2020-06-01", {"lib/a.js": "1\n"}, author="Deploy-Bot")
    assert scored()["lib/a.js"].category == "unvouched"


def test_reviewer_vouches_for_an_ai_change(repo, scored):
    repo.commit("2020-06-01", {"lib/a.js": "1\n"}, author="Ann", reviewers=["Bo"], trailer=AI)
    assert scored()["lib/a.js"].category == "thin"


def test_reviewers_can_be_left_out(repo, scored):
    repo.commit("2020-06-01", {"lib/a.js": "1\n"}, author="Ann", reviewers=["Bo"], trailer=AI)
    repo.commit("2020-06-01", {"lib/b.js": "1\n"}, author="Ann", reviewers=["Bo", "Cy"])
    got = scored(reviewers=False)
    assert got["lib/a.js"].category == "unvouched"
    assert (got["lib/b.js"].category, got["lib/b.js"].signers) == ("thin", 0)


def test_the_commit_that_created_a_file_counts_whatever_its_size(repo, scored):
    repo.commit("2020-06-01", {f"lib/s{n}.js": "1\n" for n in range(31)}, author="Ann", reviewers=["Bo", "Cy"])
    got = scored()["lib/s1.js"]
    assert (got.category, got.writers, got.signers) == ("known", 1, 2)


def test_a_later_large_commit_does_not_count(repo, scored):
    files = [f"lib/s{n}.js" for n in range(31)]
    repo.commit("2018-06-01", {f: "1\n" for f in files}, author="Ann")
    repo.commit("2020-06-01", {f: "2\n" for f in files}, author="Bo")
    got = scored()["lib/s1.js"]
    assert (got.category, got.last_human_day) == ("forgotten", "2018-06-01")


def test_a_later_commit_at_the_limit_counts(repo, scored):
    files = [f"lib/s{n}.js" for n in range(30)]
    repo.commit("2018-06-01", {f: "1\n" for f in files}, author="Ann")
    repo.commit("2020-06-01", {f: "2\n" for f in files}, author="Bo")
    assert scored()["lib/s1.js"].category == "thin"


def test_the_large_commit_limit_can_change(repo, scored):
    files = [f"lib/s{n}.js" for n in range(31)]
    repo.commit("2018-06-01", {f: "1\n" for f in files}, author="Ann")
    repo.commit("2020-06-01", {f: "2\n" for f in files}, author="Bo")
    assert scored(max_files=100)["lib/s1.js"].category == "thin"


def test_a_large_ai_change_without_a_reviewer_is_unvouched(repo, scored):
    repo.commit("2020-06-01", {f"lib/s{n}.js": "1\n" for n in range(31)}, author="Ann", trailer=AI)
    got = scored()["lib/s1.js"]
    assert (got.category, got.ai_changes) == ("unvouched", 1)


def test_history_survives_a_sweeping_rename(repo, scored):
    files = {f"lib/old{n}.js": text(n) for n in range(40)}
    repo.commit("2020-05-01", {"lib/old7.js": text(7)}, author="Ann")
    repo.commit("2020-06-01", {k: v for k, v in files.items() if k != "lib/old7.js"}, author="Bo")
    repo.commit("2020-07-01", {}, author="Bo", move={f: f.replace("old", "new") for f in files})
    got = scored()
    assert (got["lib/new7.js"].category, got["lib/new7.js"].writers) == ("thin", 1)


def test_recent_commits_are_newest_first_and_capped(repo, scored):
    shas = [repo.commit(f"2020-06-0{n}", {"lib/a.js": f"{n}\n"}) for n in range(1, 8)]
    assert scored()["lib/a.js"].recent == shas[:1:-1]
