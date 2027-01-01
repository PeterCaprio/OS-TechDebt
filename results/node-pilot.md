# Node.js pilot: what the attention map shows

History up to 31 December 2026. Open `node-map.html` in a browser to explore it.

"Nobody" below means no still-active person has a recorded change or sign-off on
the file inside the window. It does not mean that nobody understands the file.

## Main findings

1. **More core files have nobody than in 2018, under every setting tried.** With
   the default settings the share rose from 2.2% to 13.1%. The size of the rise
   depends heavily on the settings. By lines of code it is small: 0.9% to 3.7%,
   because most of these files are short.
2. **Most of that rise came before AI-tagged commits.** The share was 16.7% at the
   end of 2025. The first AI-tagged commits in Node appear in March 2026.
3. **What happened in 2026 depends on whether a sign-off counts.** With reviewers
   counted, the share fell to 13.1%. Counting writers only, it edged up, from
   20.3% to 21.6%.
4. **No Node file is "never vouched for".** Every file with counted changes has had
   a human writer or reviewer. Counting writers only, 4.3% of core files and 7.3%
   of test files have never had a recorded human writer, only reviewers.

| Core files, end of year | 2018 | 2021 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|
| Files | 370 | 575 | 719 | 779 | 957 |
| Nobody, reviewers counted | 2.2% | 11.8% | 17.0% | 16.7% | 13.1% |
| Nobody, writers only | 3.8% | 13.6% | 19.5% | 20.3% | 21.6% |
| Typical people per file | 17.5 | 9 | 9 | 8 | 8 |
| Files with an AI-tagged change | 0% | 0% | 0% | 0% | 47.5% |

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

The size is not stable. For core files in 2026, "nobody" ranges from 4.1% (five
years, commits up to 100 files, reviewers counted) to 52% (six months, commits up
to 10 files, writers only). Quote the direction, not a single figure.

The change from 2025 to 2026 is not stable either. In core code it goes up in 10 of
the 24 combinations and down in 14.

## A rule that needs changing

Commits touching more than 30 files are ignored because they were expected to be
mechanical sweeps. Many are not. They include the QUIC implementation (287 files)
and native glob (108 files): large new features, signed off by several people.

This is why 31 core files and 696 test files show "No evidence". If the commit that
created a file always counted, 29 of those 31 core files would be known or thin.
The map follows the approved rule. Changing it is recommended before the next project.

## Checks

- **Colours:** 30 random files were recalculated separately with `git log --follow`.
  29 matched. In the other, `--follow` had mistaken a new file for a renamed copy of
  one that still exists, so the map was right.
- **AI tags:** 50 tagged and 50 untagged commits from 2026 were read. No errors found.
  This only tests declared AI use. Undeclared use cannot be seen.
- **Prototype:** core figures match the design's table to within 1 point, apart from
  small differences caused by following renames.

## Limits

- A sign-off is a name on a list. It does not show how carefully anyone looked.
- Human co-authors of a commit are not counted as writers, only its main author.
- Files changed recently cannot be "forgotten", so AI-changed files look well attended
  partly because they are the files being worked on.
- Node requires review. Nothing here says what less strict projects look like.

## Recommendation

Continue to the other nine projects, with two changes first:

1. Always count the commit that created a file, whatever its size.
2. Separate sign-offs with comments from silent ones, using GitHub's review data. The
   2026 result turns on what a sign-off is worth, and git alone cannot answer that.
