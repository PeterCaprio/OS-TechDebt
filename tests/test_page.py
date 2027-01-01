import json
import re
import subprocess
from pathlib import Path

import pytest

from attention.collect import collect
from attention.page import build


@pytest.fixture(scope="module")
def seen(tmp_path_factory):
    from tests.conftest import Repo
    root = tmp_path_factory.mktemp("page")
    (root / "repo").mkdir()
    repo = Repo(root / "repo")
    repo.commit("2018-06-01", {"lib/a.js": "1\n" * 50}, author="Zelda", reviewers=["Yorick", "Xavier"])
    for n in range(3):
        repo.commit("2018-12-01", {f"docs/{n}": "x"}, author="Zelda", reviewers=["Yorick", "Xavier"])
    repo.commit("2026-06-01", {"src/b.cc": "1\n" * 30, "test/parallel/t.js": "1\n"}, author="Wanda",
                trailer="Assisted-by: Codex")
    collect(repo.path, root / "e.sqlite", list(range(2018, 2027)))
    out = root / "map.html"
    build(root / "e.sqlite", out, "Example", "https://example.org/repo")
    run = subprocess.run(["node", str(Path(__file__).parent / "browser_check.js"), str(out)],
                         capture_output=True, text=True, timeout=90)
    assert run.returncode == 0, run.stderr
    return {"html": out.read_text(), **json.loads(run.stdout)}


def test_opens_on_the_agreed_view(seen):
    assert seen["opening"] == {"year": "2026", "window": "2y", "scope": "core", "reviewers": True}


def test_year_changes_the_summary(seen):
    assert re.search(r"Known\s+1 file", seen["early"]["summary"])
    assert re.search(r"Forgotten\s+1 file", seen["summary"])
    assert re.search(r"Never vouched for\s+1 file", seen["summary"])


def test_five_years_is_off_for_2018(seen):
    assert seen["early"]["fiveDisabled"] is True


def test_clicking_a_tile_shows_its_evidence(seen):
    assert "lib/a.js" in seen["detail"] or "src/b.cc" in seen["detail"]
    assert seen["links"] and all(re.fullmatch(r"https://example\.org/repo/commit/[0-9a-f]{12}", x) for x in seen["links"])


def test_files_can_be_reached_by_keyboard(seen):
    assert "lib/a.js" in seen["keyboardDetail"]


def test_tests_can_be_included(seen):
    assert re.search(r"Never vouched for\s+2 files", seen["withTests"])


def test_works_offline_without_errors(seen):
    assert (seen["requests"], seen["errors"]) == ([], [])


def test_fits_a_phone(seen):
    assert seen["phoneOverflow"] <= 0


def test_page_holds_no_names_or_addresses(tmp_path, seen):
    import base64
    import gzip
    packed = re.search(r'<script id="data"[^>]*>([^<]+)</script>', seen["html"]).group(1)
    everything = seen["html"] + gzip.decompress(base64.b64decode(packed)).decode()
    for private in ("Zelda", "Yorick", "Xavier", "Wanda", "@x.org"):
        assert private.lower() not in everything.lower()


def test_page_makes_only_the_agreed_claim(seen):
    assert "recorded human attention" in seen["html"].lower()
    assert "lower bound" in seen["html"].lower()


def test_legend_has_only_colours_that_can_occur(seen):
    assert "No evidence" not in seen["summary"]
