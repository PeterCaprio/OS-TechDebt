# Node.js pilot: what the attention map shows

History up to 31 December 2026. Open `node-map.html` in a browser to explore it.

"Nobody" below means no still-active person has a recorded change or sign-off on
the file inside the window. It does not mean that nobody understands the file.

## Main findings

1. **More core files have nobody than in 2018, under every setting tried.** With
   the default settings the share rose from 2.2% to 10.0%. The size of the rise
   depends heavily on the settings. By lines of code it is small: 0.9% to 1.6%,
   because most of these files are short.
2. **The rise came before AI-tagged commits.** The share was 16.1% at the end of 2025
   and fell in 2026. The first AI-tagged commits in Node appear in March 2026.
3. **In 2026, attention came back mainly through reviewers.** With reviewers counted,
   the share fell from 16.1% to 10.0%. Counting writers only, it barely moved, from
   19.6% to 19.1%.
4. **A new kind of file appeared in 2026: reviewed by people, but never recorded as
   written by one.** That is 4.7% of core files and 10.3% of test files, up from
   none in 2025. Every one has at least one human reviewer on record, so with
   reviewers counted no Node file is "never vouched for".

| Core files, end of year | 2018 | 2021 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|
| Files | 370 | 575 | 719 | 779 | 957 |
| Nobody, reviewers counted | 2.2% | 10.6% | 16.6% | 16.1% | 10.0% |
| Nobody, writers only | 3.8% | 12.2% | 18.9% | 19.6% | 19.1% |
| Typical people per file | 17.5 | 10 | 9 | 8 | 8 |
| Files with an AI-tagged change | 0% | 0% | 0% | 0% | 49.1% |

## Reviewers were stretched in 2026

| | 2025 | 2026 | Change |
|---|---|---|---|
| Commits | 2,585 | 4,771 | +85% |
| Still-active people at year end | 101 | 147 | +46% |
| Sign-offs | 8,746 | 12,429 | +42% |
| Sign-offs per commit | 3.38 | 2.61 | -23% |

AI-tagged commits were 1,123 of the 4,771 (23.5%, a lower bound). The timing fits
AI adding to the volume, but this does not show that AI caused it: untagged commits
also rose, from 2,585 to 3,648.

## How far the result depends on the rules

The 2018 to 2026 rise appears in all 24 combinations of window, commit-size limit
and reviewer setting for core files, and in all 24 with tests included. Five-year
windows start from 2019. The full table is `node-sensitivity.csv`.

The size is not stable. For core files in 2026, "nobody" ranges from 2.9% (five
years, commits up to 100 files, reviewers counted) to 48% (six months, commits up
to 10 files, writers only). Quote the direction, not a single figure.

The change from 2025 to 2026 is less clear. In core code it goes down in 19 of the 24
combinations and up in 5. All 5 count writers only.

## What changed from the first version of this note

The first version ignored every commit touching more than 30 files. Many turned out to
be large new features, such as the QUIC implementation (287 files) and native glob (108
files), signed off by several people. The commit that created a file now always counts.

- The 2026 core figure went from 13.1% to 10.0%.
- **One finding was reversed.** The first version said writers-only attention got
  slightly worse in 2026 (20.3% to 21.6%). It is now flat to slightly better.
- "No evidence" can no longer happen, so that colour was removed.

## Checks

- **Colours:** 30 random files were recalculated separately with `git log --follow`, and
  all 30 matched. An earlier set of 30, under the old rule, had one difference, caused
  by `--follow` mistaking a new file for a renamed copy of one that still exists.
- **AI tags:** 50 tagged and 50 untagged commits from 2026 were read. No errors found.
  This only tests declared AI use. Undeclared use cannot be seen.
- **Prototype:** under the old rule, core figures matched the design's table to within 1
  point.

## Limits

- A sign-off is a name on a list. It does not show how carefully anyone looked.
- A file split or moved in a large commit, where git does not recognise the move, looks
  newly created, so its author and reviewers are counted.
- Human co-authors of a commit are not counted as writers, only its main author.
- Files changed recently cannot be "forgotten", so AI-changed files look well attended
  partly because they are the files being worked on.
- Node requires review. Nothing here says what less strict projects look like.

## Recommendation

Continue to the other nine projects, and use GitHub's review data to separate sign-offs
with comments from silent ones. The 2026 recovery rests on what a sign-off is worth, and
git alone cannot answer that.
