# Node.js Human Attention Map Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One offline web page that colours every core and test file in Node.js by recorded human attention, 2018 to 2026, plus a results note.

**Architecture:** `collect` reads a full git clone once into a SQLite evidence file. `score` applies the rules to that evidence for any year, window and setting. `page` and `report` turn scores into an HTML page and CSV tables.

**Tech Stack:** Python 3 standard library, git, pytest, plain JavaScript canvas.

**Spec:** `docs/superpowers/specs/2027-01-01-node-attention-map-design.md`

## Global Constraints

- Core is `lib/` and `src/`. Tests is `test/` without `test/fixtures/`. `deps/`, images, JSON, Markdown, snapshots and certificates are out.
- Snapshots: mainline at the end of each year, 2018 to 2026, UTC.
- Windows: 182, 365, 730 and 1826 days. The 1826-day window is off for 2018.
- A change counts if it is not a merge and touches 30 files or fewer.
- Still active: at least 3 changes written or reviewed in the 180 days before the snapshot.
- Known is 3 or more people, thin is 1 or 2.
- Names and email addresses never appear in a committed file. `data/` is git-ignored.
- The page says "recorded human attention", never "understanding". AI shares are labelled as a lower bound.
- The page must not rely on colour alone.

## Review Focus

- A reviewer line quoted from an imported V8 commit (indented): it must not count as a Node review. (Task 1)
- One person using two addresses or an accented and unaccented name: one person, not two. (Task 2)
- A file deleted and restored by a revert: it keeps its earlier history. (Task 3)
- A file name with spaces or non-ASCII characters: collected normally. (Task 3)
- An old path reused by a new file after a rename: the new file does not inherit history. (Task 3)

---

### Task 1: Reading commit messages

**Files:** Create `attention/__init__.py`, `attention/settings.py`, `attention/parse.py`; Test `tests/test_parse.py`

**Interfaces:**
- Produces: `settings` constants `CORE, TESTS, EXCLUDE, YEARS, WINDOWS, MAX_FILES, ACTIVE_DAYS, ACTIVE_MIN, KNOWN_MIN`; `in_scope(path: str) -> bool`; `parse.is_bot(name: str, email: str) -> bool`; `parse.is_ai_tagged(message: str) -> bool`; `parse.reviewers(message: str) -> list[tuple[str, str]]`

- [ ] **Step 1: Write failing tests** asserting:
  - tagged: `Assisted-by: Grok`, `Assisted-By: a closed-source coding agent`, `Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>`, `Co-authored-by: Cursor <cursoragent@cursor.com>`, `Made-with: Cursor`, `Claude-Session: https://claude.ai/code/session_x`
  - not tagged: `Co-authored-by: Claudio W <c@example.com>`, a subject mentioning "copilot", an indented `    Assisted-by: Codex`
  - `reviewers` returns name and email pairs for any letter case, accepts a missing email, and ignores indented lines
  - bots: `Node.js GitHub Bot`, `dependabot[bot]`, `nodejs-github-bot`; not a bot: `Abbott Lee`
  - scope: `lib/fs.js` and `test/parallel/a.js` in; `deps/v8/a.cc`, `test/fixtures/a.js`, `lib/a.json`, `tools/a.py` out
- [ ] **Step 2: Run** `pytest tests/test_parse.py -q`. Expected: import error.
- [ ] **Step 3: Implement.** Any unindented `Assisted-by:` counts as AI-tagged, because every such line in Node's history names an AI.
- [ ] **Step 4: Run again.** Expected: all pass.
- [ ] **Step 5: Commit** "Read AI markers and reviewers from commit messages".

### Task 2: Merging identities

**Files:** Create `attention/people.py`; Test `tests/test_people.py`

**Interfaces:**
- Produces: `people.merge(pairs: Iterable[tuple[str, str]]) -> dict[tuple[str, str], int]`. Two pairs share an id if they share an email or a folded name (case, accents and a trailing `(...)` removed).

- [ ] **Step 1: Write failing tests:** the same email with two names is one id; `Michaël Z` and `Michael Z` are one id; an empty email never joins people; `noreply@github.com` never joins people; different people stay separate.
- [ ] **Step 2: Run.** Expected: import error. **Step 3: Implement** with union-find. **Step 4: Run.** Expected: pass.
- [ ] **Step 5: Commit** "Merge a person's names and addresses".

### Task 3: Collecting evidence

**Files:** Create `attention/collect.py`, `tests/conftest.py` (builds small git repositories with fixed dates); Test `tests/test_collect.py`

**Interfaces:**
- Consumes: Tasks 1 and 2.
- Produces: `collect(repo: Path, db: Path, years: list[int]) -> None`, writing tables
  `commits(pos, sha, day, ai, bot, nfiles)`, `touches(pos, file)`, `roles(pos, person, role)` with role `wrote`, `prompted` or `signed_off`, `snapshots(year, sha, pos)`, `snapshot_files(year, file, path, lines)`. Command line: `python -m attention.collect REPO DB`.

- [ ] **Step 1: Write failing tests:** a renamed file keeps one file id; a rename in a 40-file commit does too; a deleted and restored file keeps its id; a reused old path gets a new id; `lib/é a.js` is collected; an AI-tagged author gets `prompted`; a bot gets no role; an author reviewing their own change gets no `signed_off`; merges are skipped; line counts match; a snapshot ignores later commits.
- [ ] **Step 2: Run.** Expected: import error.
- [ ] **Step 3: Implement** from one `git log --reverse --topo-order --no-merges -M --name-status -z` pass, with a path-to-id table copied at each snapshot commit. A delete leaves the entry in place; a rename moves it.
- [ ] **Step 4: Run.** Expected: pass.
- [ ] **Step 5: Commit** "Collect attention evidence from git history".

### Task 4: Scoring

**Files:** Create `attention/score.py`; Test `tests/test_score.py`

**Interfaces:**
- Consumes: the Task 3 tables.
- Produces: `load(db: Path) -> Evidence`; `score(ev, year: int, window: int, reviewers: bool = True, max_files: int = 30) -> list[FileScore]`; `FileScore(path, lines, category, writers, signers, ai_changes, last_human_day, recent)`. `signers` leaves out anyone already in `writers`. Categories: `known`, `thin`, `forgotten`, `unvouched`, `no_evidence`.

- [ ] **Step 1: Write failing tests** on an invented repository: each category appears for the right file; an AI-tagged change with one reviewer is `thin`, and `unvouched` when reviewers are off; a file whose only people went inactive is `forgotten`; a file touched only by a 31-file commit is `no_evidence`, and a 30-file commit counts; changes outside the window do not count as current.
- [ ] **Step 2: Run.** Expected: import error. **Step 3: Implement.** **Step 4: Run.** Expected: pass.
- [ ] **Step 5: Commit** "Score files by recorded human attention".

### Task 5: The page

**Files:** Create `attention/page.py`, `attention/page.html`; Test `tests/test_page.py`

**Interfaces:**
- Consumes: Task 4.
- Produces: `build(db: Path, out: Path, project: str, repo_url: str) -> None`. Command line: `python -m attention.page DB OUT`.

- [ ] **Step 1: Write failing tests:** the file has no `http` resource loads and contains no person's name or email from the test repository; in a browser, the page opens on core, 2026, two years, reviewers on; changing the year changes the summary; 2018 disables five years; clicking a tile shows counts and commit links; there are no console errors.
- [ ] **Step 2: Run.** Expected: fail. **Step 3: Implement** a grouped treemap on canvas with patterns as well as colours, a folder table, keyboard access through that table, and light and dark themes. Validate the palette with the dataviz script.
- [ ] **Step 4: Run, then look at screenshots** at desktop and phone width.
- [ ] **Step 5: Commit** "Show the attention map as one offline page".

### Task 6: Node results

**Files:** Create `attention/report.py`, `results/node-map.html`, `results/node-summary.csv`, `results/node-sensitivity.csv`, `results/node-pilot.md`; Modify `README.md`; Test `tests/test_report.py`

**Interfaces:**
- Consumes: Tasks 3 to 5.
- Produces: `write_tables(db: Path, out_dir: Path) -> None`.

- [ ] **Step 1: Write a failing test:** sensitivity has one row for each year, window, sweep limit (10, 30, 100) and reviewer setting, without 2018 at five years; shares in a row add to 1.
- [ ] **Step 2: Implement and run on the full Node clone.**
- [ ] **Step 3: Check 30 random files**, spread over the colours, against a separate calculation from `git log --follow`. Expected: 30 of 30, or a bug to fix.
- [ ] **Step 4: Read 50 tagged and 50 untagged commits from 2026.** Report the errors found.
- [ ] **Step 5: Explain differences** from the prototype table in the spec.
- [ ] **Step 6: Write the results note**, leading with any setting that flips the 2018 to 2026 trend, and a recommendation on the other nine projects.
- [ ] **Step 7: Run the whole test suite, then commit** "Add Node.js pilot results".
