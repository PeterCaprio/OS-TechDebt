# Human attention map: Node.js pilot

Status: approved by Peter on 2027-01-01. Changed by Peter after the first results: the
commit that created a file always counts, which removed the "No evidence" colour.

Labels used below: **[Peter]** is something Peter decided. **[Call]** is a
proposal made while writing this, open to change.

## Why

As AI writes more open source code, the worry is not only bad code but code that
no person has really looked at. Linters cannot see that. This project maps where
recorded human attention is, and is not, in large open source projects, and how
that changed before and after AI coding tools arrived.

The full project covers about 10 projects **[Peter]**. This design covers the
first one, Node.js **[Peter]**, which is used to settle the rules cheaply. Node
names its reviewers in its commit messages (92% or more of commits every year
since 2015), so its git history is enough by itself.

## What the map may claim

It shows **recorded human attention**: a person wrote or signed off on a change.
It never claims that anybody understands the code. A reviewer's name does not
prove careful reading, and a person can use AI without leaving a trace.

## Goals

1. One web page that shows every in-scope Node file, coloured by attention, with
   a slider from 2018 to 2026.
2. Forgotten code kept visibly separate from code no human ever vouched for.
3. Every colour traceable to the commits behind it.
4. A short results note saying what the map shows, how far it depends on the
   chosen rules, and whether to continue to the other nine projects.

## Non-goals for the pilot

- The other nine projects, and any GitHub review data (comments, silent
  approvals, AI-only reviews).
- Testing whether dark code breaks more often. That is a later step.
- Guessing AI authorship from coding style.
- Publishing the page anywhere outside this repository.

## It has failed if

- It blames AI for ordinary ageing of old code.
- It names or ranks individual people.
- It reduces everything to one score whose ingredients are hidden.

## What a viewer sees

```
Node.js   [2018 ──────────●── 2026]   Window [6m|1y|2y|5y]
Show: (•) core  ( ) core + tests      Count reviewers: [x]
┌──────────────────┬───────────┬─────────┐
│ lib/internal     │ src       │ crypto  │
│ ███████████▓▓░░  │ ██████▓░░ │ ███████ │
└──────────────────┴───────────┴─────────┘
█ known  ▓ thin  ░ forgotten  ✖ never vouched for
```

- Each tile is a file, sized by its line count in that year and grouped by folder.
- Clicking a tile shows how many people wrote it, how many signed off, how many
  AI-tagged changes it had, the date of the last human change, and links to up to
  five recent commits. It gives counts, not names.
- A summary line gives the share of files and of lines in each colour.
- An optional outline marks files with an AI-tagged change inside the window.
- The page opens on core code, year 2026, two-year window, reviewers counted.

## Rules

**Files.** "Core" is `lib/` and `src/`. "Tests" is `test/` without
`test/fixtures/`. Vendored code in `deps/` is always left out. Images, JSON,
Markdown, snapshots and certificates are left out.

**Snapshots.** The mainline at the end of each year, 2018 to 2026. Earlier years
are skipped because reviewer names only become reliable in 2015, and a window
needs history behind it. The five-year window is switched off for 2018, because it
would reach back to 2014, when only a third of commits named a reviewer.

**Changes that count.** Non-merge commits touching 30 files or fewer
**[Call]**. Larger sweeps, such as renames and reformatting, touch files without
anybody studying them. The commit that created a file always counts, whatever its
size, because many large commits are new features **[Peter]**. File history is followed through renames, including
renames made in a sweep.

**Who counts as a person.**
- The author of a change, unless the change is AI-tagged or the author is a bot.
- Each person in a `Reviewed-By:` line, other than the author and bots.
- The author of an AI-tagged change is recorded separately, as "prompted", and
  does not count as attention **[Call]**. Other people who reviewed it do count.
- Different names and addresses for one person are merged with Node's `.mailmap`.

**Still active.** At least 3 changes written or reviewed in the 180 days before
the snapshot **[Call]**.

**AI-tagged.** The commit message has an explicit marker from a maintained list,
for example `Co-authored-by: Claude`, or `Assisted-by:` naming a tool. Shares are
always labelled as a lower bound.

**Colours.** Checked in this order, using still-active people inside the window:

| Colour | Rule |
|---|---|
| Known | 3 or more people |
| Thin | 1 or 2 people |
| Forgotten | Nobody now, but a human wrote or reviewed it at some earlier point, or has since gone inactive |
| Never vouched for | Has counted changes, but every one was AI-tagged or by a bot, and no other human reviewed any of them |

Turning "Count reviewers" off applies these rules to writers alone.

## What the prototype already showed

Throwaway scripts were run on 50,147 Node commits to check that the map would
have contrast. They did not follow renames, and they used the first version of the
large-commit rule, which had a "No evidence" colour. Core code at the end of 2026:

| Window | Known | Thin | Forgotten | No evidence |
|---|---|---|---|---|
| 6 months | 63% | 7% | 26% | 3% |
| 1 year | 71% | 8% | 18% | 3% |
| 2 years | 81% | 6% | 10% | 3% |
| 5 years | 88% | 5% | 4% | 3% |

- With tests included, a two-year window gives 40% known and 40% forgotten.
- **"Never vouched for" is empty in Node.** The pilot therefore cannot show that
  colour working on real data. It is tested on an invented history instead, and
  gets its first real test on a project with lighter review.
- **The sweep limit matters.** Ignoring commits over 10, 30 or 100 files leaves
  22%, 13% or 10% of core files with nobody.
- **A few people sign off on a lot.** The busiest reviewer appears on 27% of the
  past year's commits. Without the top five, the typical core file drops from 8
  people to 5, while the share with nobody barely moves (13% to 14%).
- Leaving out bots did not change the share of core files with nobody, or the
  typical number of people per file.

## Approaches considered

1. **Git history only, for all projects.** Fast and free, but it only works fully
   for projects that record reviewers in commits.
2. **Node pilot from git, then GitHub review data for the other nine.** Settles
   the rules on easy data first. The cost is a second way of collecting data
   later. **Picked by Peter.**
3. **All 10 from the start.** Gives the comparison sooner, but every rule change
   means redoing all 10.

## How it fits together

Three separate steps, so that rules can change without collecting data again:

1. **Collect.** Read a full Node clone and write one evidence record per file,
   per person, per change: date, file, commit, person, role, whether AI-tagged,
   and number of files in the change. Roles for the pilot are wrote, prompted and
   signed off. Later projects add roles such as commented or silently approved.
2. **Score.** Apply the rules to the evidence for each year, window and reviewer
   setting. Thresholds live in one settings file.
3. **Show.** Build one self-contained HTML page that works offline.

Python for the first two steps and plain JavaScript for the page **[Call]**.
No server and no account. The Node clone and the evidence records, which contain
names and email addresses, stay out of the repository. Only code, scored results
without names, the page and the results note are committed.

## How we will know it is right

- **Invented history:** a small made-up repository covers every colour, a rename,
  a sweep, a bot, an AI-tagged change with and without a reviewer, and a person
  who becomes inactive.
- **Hand check of colours:** 30 random files, spread over the colours, are worked
  out by hand from git. Any mismatch is a bug to fix, not an error rate to accept.
- **Hand check of AI tags:** 50 tagged and 50 untagged commits from 2026 are read,
  and the errors are reported.
- **Comparison with the prototype:** large differences from the table above must be
  explained, for example by following renames.
- **Sensitivity:** the results note repeats the main finding with each window, with
  sweep limits of 10, 30 and 100, and with reviewers on and off. The main finding is
  the change from 2018 to 2026 in the share of core files with nobody (forgotten
  and never vouched for together). If its direction flips under any
  setting, the note says so first.

## Deciding whether to continue

Continue to the other nine if the checks pass and the trend survives the
sensitivity test. If the picture mostly reflects the chosen thresholds, fix the
measure or stop. A finding that AI made no difference in Node is a valid result
and not a reason to stop, because Node's review rules are unusually strict.

## Left to the builder

Tile layout, exact colours (they must work for colour-blind viewers and not rely
on colour alone), file formats, script structure and libraries.
