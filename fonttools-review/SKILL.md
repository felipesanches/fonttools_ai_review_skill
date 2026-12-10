---
name: fonttools-review
description: fontTools code review against the conventions fontTools maintainers enforce in review — correctness against the font specs, regression tests that actually fail without the fix, black, scope, and PR hygiene — plus a queue triage of open pull requests. Use when reviewing a fonttools/fonttools pull request, a branch or commit range, or uncommitted changes in a fontTools checkout; when checking a change before submitting it to fontTools; or when triaging the open PR queue for duplicates and readiness.
argument-hint: "[PR number or URL | git ref or range | paths | queue]"
---

# fontTools review

Review a change the way a fontTools maintainer would: confirm it is **correct**, that it is **proven** by a test that fails without it, that it fixes the **cause** and every **sibling** of the bug, and that it is **in scope**. Then flag what a maintainer would otherwise ask for or fix in a follow-up commit. Every finding cites a rule. Style that fontTools accepts is never a finding, however much it differs from the reviewer's taste.

The maintainers are not short of contributions. What they lack is time to verify them. The review's job is to save that time: reproduce the claim, try to break the change, check for competing PRs, and give a verdict a maintainer can act on in a minute. AI assistance is not a finding. The maintainers use AI tools themselves (`Assisted-by: OpenAI Codex`, `Co-authored-by: Claude …` trailers on their own commits). An unverified claim is a finding.

## Calibration

These govern every step:

- **The module's existing style wins.** fontTools is old and mixed: `camelCase` dominates in `ttLib`, `varLib`, `pens` and `cffLib`, `snake_case` in newer modules. Match naming and layout findings against the file, not against PEP 8.
- **Existing bad code is no precedent.** Style follows the file. Correctness, error handling and API habits don't. A bare `assert` used to validate font data is a finding in new code, even when the line above has one.
- **Scope is the change.** Judge the lines the change adds or modifies, plus any untouched code that the change makes wrong. Legacy problems in untouched lines go under **Outside this change**.
- **Accepted variation** (never a finding on its own): `%`-formatting, `.format()` or f-strings (but logging calls pass arguments lazily, S-3); `camelCase` or `snake_case` where the module mixes them; unittest classes or plain pytest functions in an existing test module of that style; type annotations or none (S-8); `"double"` quotes (black enforces them anyway); a missing NEWS.rst entry (the release manager writes NEWS at release time).
- **Tiers**, from the maintainer's view:
  - **Blocking**: would hold up or revert the change. Wrong output for some valid font. A crash or silent data loss. An untrusted-input hole. A public API break. A failing CI job. A duplicate of a better PR. Out of scope for the project.
  - **Tidy**: something a maintainer routinely asks for in review, or fixes themselves in a follow-up commit. Most test-quality and structure findings are here.
  - **Nit**: optional polish. Report a few at most. Maintainers merge good-enough work and push small follow-ups themselves.
- **Maintainer decisions are not findings.** Some questions are not the reviewer's to settle: a change in `ttx` output or in compiled font bytes, a new public API or CLI option, a new dependency, a new table format, a behaviour change with users downstream. List them under **Needs a maintainer decision**, with the evidence, and don't count them against the PR.

## Steps

### 1. Pin the change

The argument picks the mode:

- **`queue`**: triage the open PR queue instead of reviewing one change. See [QUEUE.md](QUEUE.md) and skip the remaining steps.
- **PR number or `github.com/fonttools/fonttools/pull/N` URL**: `gh pr view N -R fonttools/fonttools --json number,title,body,author,authorAssociation,url,headRefOid,baseRefName,commits,files,closingIssuesReferences,statusCheckRollup` and `gh pr diff N -R fonttools/fonttools`. Without `gh` authentication, use `curl -s https://api.github.com/repos/fonttools/fonttools/pulls/N` (and `/files`, `/commits`). Unauthenticated, that API allows 60 requests an hour, so spend them on metadata and comments and get the code through git.
  Work in a **scratch clone**, never in the user's checkout: `$SCRATCH=${TMPDIR:-/tmp}/fonttools-review` (create it), clone `https://github.com/fonttools/fonttools.git` into `$SCRATCH/fonttools` once and reuse it, then `git fetch origin main pull/N/head:refs/pr/N`. Set `BASE=$(git merge-base origin/main refs/pr/N)`. Add detached worktrees `$SCRATCH/wt-N-head` at `refs/pr/N` and `$SCRATCH/wt-N-base` at `$BASE`. Note whether the head still merges cleanly into current main (`git merge-tree --write-tree origin/main refs/pr/N`). A conflict is Tidy (P-7) unless it shows that main already fixed the bug, which makes the PR a duplicate (P-4).
  PR mode writes nothing to GitHub until step 9.
- **Ref or range** (`main`, `abc123..HEAD`): `git diff <base>...<head>` and `git log --format='%h %s%n%n%b' <base>..<head>`. Use worktrees for base and head as above.
- **Paths, or nothing**: the working tree. `git diff HEAD -- <paths>` plus untracked files from `git status --porcelain -- <paths>`, read whole. The base is `HEAD`. Build the base worktree from `HEAD` in the scratch directory. Don't stash or check out anything in the user's tree.

Also collect the **linked issue**: the PR body's `#N` references and `closingIssuesReferences`. Read the issue and its maintainer comments (`gh issue view N -R fonttools/fonttools --comments`). A maintainer often says there how the bug should be fixed, or that it shouldn't be.

Done when you hold the diff, the file list, the commit messages, the PR title and body, the linked issue with its discussion, and base and head worktrees.

### 2. Look for competing work

Before reading any code, search for other PRs that address the same issue or the same code. The queue regularly has several outside PRs for one issue, and a maintainer sometimes replaces an outside PR with their own:

- `gh pr list -R fonttools/fonttools --state all --search "<issue number>"` and `--search "<function or file name>"`. Without `gh`, use `https://api.github.com/search/issues?q=repo:fonttools/fonttools+is:pr+<terms>`.
- `git log origin/main --oneline -S '<key identifier>' -- <touched files>` since `$BASE`: did main already change this?

For each competitor, note its state and how it differs. Compare them on correctness, root cause, tests and siblings, not on which came first. If main or a merged PR already fixes the bug, the review is short: say so and stop after step 8.

Done when competitors are listed with one line each, or "none found".

### 3. Read the change and each touched file

Read new files and files under about 1,500 lines whole, post-change. For longer files (`subset/__init__.py`, `otTables.py`, `otConverters.py`, `feaLib/parser.py`, `varLib/__init__.py`, `cffLib/__init__.py`), read every touched function whole, its callers (`grep -rn '<name>(' Lib/fontTools`), and enough of the rest to write the style line. For each file, note:

- **Area**: table code (`ttLib/tables/`), font compilers and builders (`feaLib`, `otlLib`, `fontBuilder`, `varLib`, `cffLib`, `colorLib`), font transformers (`subset`, `merge`, `varLib.instancer`, `scaleUpem`, `reorderGlyphs`), geometry (`pens`, `misc/bezierTools`, `cu2qu`, `qu2cu`, `misc/transform`), source formats (`ufoLib`, `designspaceLib`, `misc/plistlib`, `misc/filesystem`), CLI entry points (`main()`, `ttx`), Cython-compiled modules (step 4), tests, docs (`Doc/`, `README.rst`), build and CI (`setup.py`, `tox.ini`, `.github/`).
- **Style line**: naming case, test style (unittest or pytest), logging setup, typing or none. For a new file, write "new file".

Then read the rule files:

| When the change touches                         | Read                                       |
|-------------------------------------------------|--------------------------------------------|
| any library code under `Lib/fontTools/`         | [RULES.md](RULES.md) and [STYLE.md](STYLE.md) |
| any test, or library code that should have one  | [TESTS.md](TESTS.md)                       |
| always, in step 8                               | [SUBMISSION.md](SUBMISSION.md)             |

Done when every touched file has an area and a style line, and every caller of a changed function has been looked at.

### 4. Run the mechanical checks

**PR code is untrusted.** Running tests executes it. Before running anything in PR mode, read the whole diff for code that runs at import or collection time outside the library: `conftest.py`, `setup.py`, `Tests/**/__init__.py`, `subprocess`, sockets or URLs, writes outside a temporary directory, obfuscated or encoded blobs. If the diff touches `setup.py`, `tox.ini`, `.github/` or a `conftest.py`, or anything looks off, ask the user before running it. Otherwise run it in the scratch worktrees only.

Environment: a virtualenv in `$SCRATCH/venv` with `pytest`, the `black` version pinned in `dev-requirements.txt`, and `requirements.txt`. Create it once and reuse it (`uv venv` + `uv pip install`, or `python -m venv` + `pip`). fontTools is pure Python unless built with Cython, so run tests straight from a worktree: `cd <wt> && PYTHONPATH=Lib $SCRATCH/venv/bin/python -m pytest -p no:randomly -q <test paths>`.

Run what the environment allows. In the report, mark a check that has nothing to check `n/a`, and a check that couldn't run `skipped (<reason>)`.

- **black**: `$SCRATCH/venv/bin/black --check --diff <touched .py files>` in the head worktree, with the pinned version only, because black versions reformat differently. CI's `lint` job runs `black --check --diff .` and fails the PR. This is the review comment maintainers write most often.
- **Focused tests on head**: the test modules for every touched library module (`Tests/<package>/<module>_test.py`, plus `Tests/<package>/` when unsure) and every touched test file. Any failure is Blocking: reproduce it and say whether main fails the same way. If it does, it's pre-existing, so mention it under **Outside this change**.
- **Fails without the fix**: copy the head's test files and test data into the base worktree (`git -C <base-wt> checkout refs/pr/N -- <test paths and Tests/**/data files>`) and run the new or changed tests there. A bug fix needs at least one test that fails on the base. Record which tests fail on the base and which pass. A test that passes on both doesn't prove the fix (T-1). Restore the base worktree afterwards (`git -C <base-wt> checkout $BASE -- .` and `git clean` of the copied paths, using literal paths).
- **Wider tests**: when the change touches shared machinery (`otBase`, `otConverters`, `otData`, `ttFont`, `sstruct`, `psCharStrings`, `cffLib`, `subset`, `varLib.models`, `feaLib.builder`), run the whole package's tests, or `Tests/` entirely when time allows (a few minutes). Compare any failures with the base.
- **Optional dependencies**: `grep -nE '^(import|from) (lxml|fs|brotli|brotlicffi|zopfli|unicodedata2|scipy|munkres|sympy|uharfbuzz|skia|pathops|freetype|matplotlib|reportlab|cairo|ufoLib2|ufo2ft|glyphsLib)' <touched Lib files>`. A top-level import of an extra in a module that core code imports is Blocking (C-9). CI also runs the tests without the extras (`tox -e py-noextra`).
- **Cython**: when the change touches a compiled module (`cu2qu/cu2qu.py`, `qu2cu/qu2cu.py`, `misc/bezierTools.py`, `pens/momentsPen.py`, `varLib/iup.py`, `varLib/avar/_mapping.py`, `feaLib/lexer.py`; `setup.py` lists them), check that its `@cython.locals`/`cython.declare` types still fit the new code (an `int`-declared local can't hold `None`, a float or a big integer) and apply C-10. Building with `FONTTOOLS_WITH_CYTHON=1 pip install -e <wt>` and rerunning the tests is optional. Mark it `skipped` unless the change is in typed code.
- **CI** (PR mode): `gh pr checks N -R fonttools/fonttools`. Without `gh`, use `curl -s https://api.github.com/repos/fonttools/fonttools/commits/<headRefOid>/check-runs`. A red job is Blocking (P-7). Pull its log (`gh run view <run-id> --log-failed`) and report the error at its source line. Outside contributors' runs often wait for approval, so mark "awaiting approval" rather than red.

Done when every check has a result, `n/a` or `skipped (<reason>)`.

### 5. Apply the rules

Read each rule file from step 3 in full, then walk every added or modified line against every rule in it. The **Grep** hints find candidates fast. A hint shows where to look and is never a finding by itself.

Then do the two checks a maintainer does before anything else:

- **Root cause.** Ask why the bug happened, not only where it crashed. A guard added where the error surfaces (`if offset < 0`, `if g in d`, a `try`/`except` around the failure) often hides a wrong format string, a wrong type or a missing step elsewhere (C-1). Trace the value back to where it goes wrong.
- **Siblings.** When the change fixes one member of a family, read the others: the other formats of the table or subtable, compile versus decompile, `toXML` versus `fromXML`, CFF versus CFF2, COLRv0 versus COLRv1, quadratic versus cubic, `glyf` versus `CFF` paths, horizontal versus vertical metrics (`HVAR`/`VVAR`, `hmtx`/`vmtx`), the pen and the point-pen variant, the CLI and the API. A sibling the change should also have covered is a finding (C-2).

For a change above roughly 1,500 changed lines, when you can start subagents and aren't one yourself, split the files into groups and review each group in a parallel subagent. Hand each one the diff for its files, the style lines from step 3, the paths of the rule files, and the scratch layout. Step 6 still verifies every candidate they return.

Done when every rule has been considered against every touched file, and every sibling family has been read.

### 6. Try to break it

A plausible fix that passes its own test is the normal case. The value of the review is in finding the input where it is still wrong. For each behavioural change, spend real effort on a counterexample before accepting it, the way maintainers review:

- **Edge inputs**: empty (no glyphs, no contours, an empty lookup, an empty `FeatureList`), single-element cases, the format's limits (65535 glyphs, `Offset16` overflow, `F2Dot14` range, 255 FDs, negative and `NaN` coordinates), the default location of a variable font versus a non-default one, sparse masters, fonts with and without the optional table (`HVAR`, `GDEF`, `post` format 3, `STAT` without `fvar`).
- **Round trip**: compile → decompile → compile, and `ttx` dump → `ttx` compile → dump, on a font from `Tests/**/data` that exercises the code. Compare the base and head outputs. Any difference the PR doesn't intend is a finding. An intended one goes under **Needs a maintainer decision**.
- **Consumer behaviour**: for layout, shaping or outline changes, check what a renderer would do. Shape with `uharfbuzz` when it is installed (`hb.shape` on base and head fonts), draw with a pen, and compare. Size or speed optimisations need numbers on both sides, measured the same way.
- **Complexity**: look for loops that became quadratic, unbounded recursion, and allocations that grow with input size. Untrusted fonts can make the worst case the common case.

Write each counterexample as a few lines of Python that run on the head worktree. A counterexample that fails is a Blocking finding, with the script in the report. When none fails, say what you tried in one line under **Evidence**.

### 7. Verify every finding

For each candidate, reopen the exact line and confirm all four:

1. The change added or modified the line, or made the untouched line wrong.
2. No **Not when** clause of the rule applies.
3. For a naming or layout rule, the file doesn't already consistently do the same thing.
4. For a Blocking finding, the failure is demonstrated: a failing test, a counterexample script, a CI log, or a spec quote that the code contradicts.

A finding with no line (most submission rules) takes checks 2 and 4 only. Drop any candidate that fails checks 1–3. If a Blocking candidate fails check 4, demote it to Tidy if a maintainer would still ask for it. Otherwise drop it. A survivor that is only taste is a Nit or nothing.

### 8. Check the submission

Read [SUBMISSION.md](SUBMISSION.md) and apply it to the PR title, the description, the commit messages and the linked issue. In working-tree mode with no commits yet, put the submission reminders in the report instead.

### 9. Report

```
## fontTools review: <PR #N title | range | paths>

**Verdict: <Ready to merge | Merge after small fixes | Needs work | Superseded by #M | Duplicate of #M | Out of scope>** — <one line on why>

Evidence: black ✓ · focused tests ✓ (Tests/misc/bezierTools_test.py: 48 passed) · fails without fix ✓ (2 of 2 new tests fail on base) · wider tests skipped (not shared code) · noextra ✓ · cython n/a · CI awaiting approval · counterexamples: tried NaN, inf and degenerate control points, none failed
Competing work: #4180 (open, same issue): bounds recursion depth instead; see Blocking

### Blocking
- `Lib/fontTools/misc/bezierTools.py:1234` [C-1] `if not math.isfinite(...)` stops the recursion for non-finite bounds, but … → …

### Tidy
- ...

### Nits
- ...

### Needs a maintainer decision
- ...

### Submission
- ...

### Outside this change
- `Lib/fontTools/...:456` (untouched) ...

<one line: counts per tier and the single most important fix>
```

The verdict comes first because the reader is triaging. Pick the verdict from the findings: any Blocking finding gives **Needs work**, or **Superseded**/**Duplicate**/**Out of scope** when that is the blocker. Tidy findings only give **Merge after small fixes**. Nits only, or nothing, gives **Ready to merge**. Items under **Needs a maintainer decision** don't lower the verdict, but name them in the verdict line.

Each finding has `path:line`, a rule ID (several when one line breaks several rules, most specific first), the offending code quoted, and a concrete fix. Give a counterexample script when one exists. For a small fix, give a GitHub ```` ```suggestion ```` block. Within each section, order findings by file, then by line. A rule hit many times in one file is one finding: the first line, the count and the range. A section with no findings is left out. A review with no findings says so in one line. **Outside this change** lists a few pre-existing problems spotted in untouched code. They aren't findings and aren't counted.

Before finishing, remove the scratch worktrees (`git -C $SCRATCH/fonttools worktree remove --force <literal worktree path>`). Keep the clone and the venv for the next review.

### 10. Offer the report for GitHub

End the report with a one-line offer of the follow-ups that fit the mode: in every mode, the report as Markdown source to paste into a GitHub comment; in PR mode, posting it to the PR directly.

- **Markdown source**: on request, repeat the report unchanged as raw Markdown in one fenced code block tagged `markdown`, with nothing else inside the block. Open and close it with a fence longer than any fence the report contains (four backticks when a finding has a code block), so the inner fences survive the paste.
- **Post to the PR**: only on the user's explicit request, and choosing it from the offer counts. Show the exact text first and wait for confirmation. Then post a comment review with `gh pr review N -R fonttools/fonttools --comment --body-file <file>`, or inline comments through `gh api repos/fonttools/fonttools/pulls/N/reviews`. Approving, requesting changes or closing each needs its own explicit request. Write it the way fontTools maintainers do: thank the contributor, be short and specific, give the reproducer, and put small fixes in `suggestion` blocks. Leave out the Evidence line and **Needs a maintainer decision**, which are for the maintainer and not the contributor. Don't add AI credit lines or tool advertising to the comment.
