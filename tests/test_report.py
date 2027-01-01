import csv

import pytest

from attention.collect import collect
from attention.report import write_tables


@pytest.fixture
def tables(repo, tmp_path):
    for year in range(2018, 2027):
        repo.commit(f"{year}-12-01", {f"lib/{year}.js": "1\n", f"test/parallel/{year}.js": "1\n"})
    collect(repo.path, tmp_path / "e.sqlite", list(range(2018, 2027)))
    write_tables(tmp_path / "e.sqlite", tmp_path)
    return {n: list(csv.DictReader((tmp_path / f"node-{n}.csv").open())) for n in ("summary", "sensitivity")}


def test_sensitivity_covers_every_setting_once(tables):
    rows = tables["sensitivity"]
    keys = {(r["scope"], r["year"], r["window_days"], r["max_files"], r["reviewers"]) for r in rows}
    assert len(rows) == len(keys) == 2 * (9 * 4 - 1) * 3 * 2
    assert not [r for r in rows if (r["year"], r["window_days"]) == ("2018", "1826")]


def test_shares_add_up(tables):
    for row in tables["sensitivity"]:
        parts = [float(row[c]) for c in ("known", "thin", "forgotten", "unvouched", "no_evidence")]
        assert sum(parts) == pytest.approx(1, abs=0.001)
        assert float(row["nobody"]) == pytest.approx(sum(parts[2:]), abs=0.001)


def test_summary_counts_files_by_year(tables):
    got = [(r["year"], r["files"]) for r in tables["summary"] if r["scope"] == "core"]
    assert got == [(str(y), str(y - 2017)) for y in range(2018, 2027)]
