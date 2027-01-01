import pytest

from attention.parse import is_ai_tagged, is_bot, reviewers
from attention.settings import in_scope


@pytest.mark.parametrize("line", [
    "Assisted-by: Grok",
    "Assisted-By: a closed-source coding agent",
    "Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>",
    "Co-authored-by: Cursor <cursoragent@cursor.com>",
    "Co-authored-by: copilot-swe-agent[bot] <1+Copilot@users.noreply.github.com>",
    "Made-with: Cursor",
    "Claude-Session: https://claude.ai/code/session_x",
])
def test_explicit_ai_markers_are_tagged(line):
    assert is_ai_tagged(f"fs: fix a thing\n\nBody.\n\n{line}\n")


@pytest.mark.parametrize("message", [
    "fs: fix a thing\n\nCo-authored-by: Claudio W <c@example.com>\n",
    "doc: mention copilot and claude in guide\n",
    "deps: cherry-pick\n\n    Assisted-by: Codex\n",
])
def test_lookalikes_are_not_tagged(message):
    assert not is_ai_tagged(message)


def test_reviewers_are_read_in_any_letter_case():
    message = "x\n\nReviewed-By: Ann Lee <ann@x.org>\nreviewed-by: Bo Ek <bo@x.org>\r\n"
    assert reviewers(message) == [("Ann Lee", "ann@x.org"), ("Bo Ek", "bo@x.org")]


def test_reviewer_without_an_email():
    assert reviewers("x\n\nReviewed-By: Ann Lee\n") == [("Ann Lee", "")]


def test_reviewers_quoted_from_imported_commits_are_ignored():
    assert reviewers("deps: V8\n\n    Reviewed-by: Yang G <y@chromium.org>\n") == []


@pytest.mark.parametrize("name", ["Node.js GitHub Bot", "dependabot[bot]", "nodejs-github-bot"])
def test_bots(name):
    assert is_bot(name, "")


def test_bot_known_by_email():
    assert is_bot("Automation", "github-bot@iojs.org")


def test_a_surname_containing_bot_is_a_person():
    assert not is_bot("Abbott Lee", "abbott@x.org")


@pytest.mark.parametrize("path,expected", [
    ("lib/fs.js", True), ("src/node.cc", True), ("test/parallel/a.js", True),
    ("deps/v8/a.cc", False), ("test/fixtures/a.js", False), ("lib/a.json", False),
    ("tools/a.py", False), ("library/a.js", False),
])
def test_scope(path, expected):
    assert in_scope(path) is expected
