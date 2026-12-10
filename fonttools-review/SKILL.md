---
name: fonttools-review
description: fontTools code review against the conventions fontTools maintainers enforce in review — correctness against the font specs, regression tests that actually fail without the fix, black, scope, and PR hygiene — plus a queue triage of open pull requests. Use when reviewing a fonttools/fonttools pull request, a branch or commit range, or uncommitted changes in a fontTools checkout; when checking a change before submitting it to fontTools; or when triaging the open PR queue for duplicates and readiness.
argument-hint: "[PR number or URL | git ref or range | paths | queue]"
---

# fontTools review

Review a change the way a fontTools maintainer would: confirm it is **correct**, that a test which fails without it **proves** it, that it fixes the **cause** and every **sibling** of the bug, and that it is **in scope**. Then flag what a maintainer would otherwise ask for, or fix in a follow-up commit. Every finding cites a rule. Style that fontTools accepts is never a finding, however much it differs from the reviewer's taste.

The maintainers are not short of contributions. They are short of time to verify them. This review saves that time: it reproduces the claim, tries to break the change, checks for competing PRs, and ends in a verdict a maintainer can act on in a minute. AI assistance is not a finding. The maintainers use AI tools themselves (`Assisted-by: OpenAI Codex` and `Co-authored-by: Claude …` trailers on their own commits). An unverified claim is a finding.

## Calibration

These govern every step:

- **The module's existing style wins.** fontTools is old and mixed. `camelCase` dominates in `ttLib`, `varLib`, `pens` and `cffLib`, and `snake_case` in newer modules. Judge naming and layout against the file, not against PEP 8.
- **Existing bad code is no precedent.** Style follows the file. Correctness, error handling and API habits don't. A bare `assert` that validates font data is a finding in new code, even when the line above has one.
- **Scope is the change.** Judge the lines the change adds or modifies, plus any untouched code that the change makes wrong or claims to fix. Legacy problems in untouched lines go under **Outside this change**.
- **Accepted variation** (never a finding on its own):
  - `%`-formatting, `.format()` or f-strings (but logging calls pass arguments lazily, S-3);
  - `camelCase` or `snake_case` where the module mixes them;
  - unittest classes or plain pytest functions in an existing test module of that style;
  - type annotations or none (S-8);
  - a missing NEWS.rst entry (P-9).
- **Tiers**, from the maintainer's view:
  - **Blocking**: would hold up or revert the change. Wrong output, a crash or silent data loss for input that can come from a font or a source file. An untrusted-input hole. A public API break. A failing CI job. An output-size or run-time regression over about 2× on realistic input. A duplicate of a better PR. Out of scope for the project.
  - **Tidy**: something a maintainer routinely asks for in review, or fixes themselves in a follow-up commit. Most test-quality and structure findings are here. Wrong results for input that no font or source file can produce (`1e300` coordinates, NaN passed straight to an API) are Tidy unless they crash the interpreter. So is a change that turns an existing crash into a wrong result, when a sibling already behaves that way and the input is rare. So is a regression for input that only the Python API can produce (an unnamed axis object, a hand-built table) and that no font or source file can, unless documentation promises it works.
  - **Nit**: optional polish. Report a few at most. Maintainers merge good-enough work and push small follow-ups themselves.
- **Maintainer decisions are not findings.** Some questions aren't the reviewer's to settle: a change in `ttx` output or in compiled font bytes, a new public API or CLI option, a new dependency, a new table format, a policy choice (warn or fail, an exact or approximate answer), and any question the contributor asks the maintainers in the PR. List them under **Needs a maintainer decision**, with the evidence, and don't count them against the PR. The tie-breaker: a change that contradicts the documented behaviour of a format (`Doc/source`, the spec), or that breaks input that worked on the base and that a font or source file can produce, is Blocking (C-5, C-6), not a decision. When an old issue comment and the documentation disagree, report both, judge by the documentation, and list the conflict as a decision. A deliberate change from a wrong value to `None` or to an exception is a decision. A value that used to be right and now isn't is a break.

## Steps

### 1. Pin the change

The argument picks the mode:

- **`queue`**: triage the open PR queue instead of reviewing one change. See [QUEUE.md](QUEUE.md) and skip the remaining steps.
- **PR number or `github.com/fonttools/fonttools/pull/N` URL**: PR mode, described below.
- **Ref or range** (`main`, `abc123..HEAD`): `git diff <base>...<head>` and `git log --format='%h %s%n%n%b' <base>..<head>`. Build the worktrees as in PR mode, from those refs.
- **Paths, or nothing**: the working tree. `git diff HEAD -- <paths>`, plus the untracked files from `git status --porcelain -- <paths>`, read whole. The base is `HEAD`. Build the base worktree from `HEAD` in the scratch directory, and copy the changed files into a head worktree. Don't stash or check out anything in the user's tree.

**Scratch layout.** Work in a scratch clone, never in the user's checkout:

```sh
SCRATCH="${TMPDIR:-/tmp}/fonttools-review"; mkdir -p "$SCRATCH"
[ -d "$SCRATCH/fonttools" ] || git clone https://github.com/fonttools/fonttools.git "$SCRATCH/fonttools"
cd "$SCRATCH/fonttools" && git fetch origin main "+pull/$N/head:refs/pr/$N"   # + : the PR may have been force-pushed
BASE=$(git merge-base origin/main "refs/pr/$N")
git worktree add --detach "$SCRATCH/wt-$N-head" "refs/pr/$N"
git worktree add --detach "$SCRATCH/wt-$N-base" "$BASE"
git merge-tree --write-tree origin/main "refs/pr/$N" >/dev/null; echo "merge-tree exit $?"   # 0 clean, 1 conflicts
```

`git merge-tree --write-tree` needs git 2.38 or later. A merge conflict with main is Tidy (P-7), unless main already fixed the bug, which makes the PR a duplicate (P-4). If a worktree path is left over from an earlier run, remove it first (`git worktree remove --force <path>`). If another process holds a git lock, wait and retry.

**GitHub data.** With an authenticated `gh`:
- `gh pr view N -R fonttools/fonttools --json number,title,body,author,authorAssociation,headRefOid,commits,files,closingIssuesReferences,statusCheckRollup,comments,reviews`;
- `gh api repos/fonttools/fonttools/pulls/N/comments` for the inline review comments;
- `gh api repos/fonttools/fonttools/issues/<issue>` and `gh api repos/fonttools/fonttools/issues/<issue>/comments` for each linked issue (`gh issue view` fails on this repository with a Projects-classic GraphQL error). A linked number can be a PR, not an issue.

Without authentication, the core API allows 60 requests an hour, shared by everything on the machine. The search API is a separate 10 a minute. A review needs about six core requests. Get the code through git, not the API.

| request (`https://api.github.com/repos/fonttools/fonttools/…`) | gives                                                   |
|------------------------------------------------------------------|---------------------------------------------------------|
| `pulls/N`                                                        | title, body, author, head SHA (ignore `mergeable`, which is often `null`) |
| `issues/N/comments`                                              | the PR's conversation, including maintainers' requests  |
| `pulls/N/comments` and `pulls/N/reviews`                         | inline comments and review summaries                    |
| `issues/<issue>` and `issues/<issue>/comments`                   | the linked issue and its discussion                     |
| `commits/<headSHA>/check-runs`                                   | CI results                                              |

**Linked issue.** Look in the PR body for `#N` references, and also use `closingIssuesReferences`. A reference can point to another repository (`harfbuzz/harfbuzz#6007`, a link to googlefonts or unified-font-object). Read it there, and write references as `owner/repo#N` in the report. A maintainer often says in the issue how the bug should be fixed, or that it shouldn't be. Collect the **requests already made** on the PR too: anything a maintainer has asked for is tagged "(already requested by @name)" in the report, so the review doesn't repeat it as news.

Done when you hold the diff, the file list, the commit messages, the PR title and body, the PR's own comments, the linked issue with its discussion, and the base and head worktrees.

### 2. Look for competing work

Before reading any code, search for other PRs that address the same issue or the same code. The queue regularly has several outside PRs for one issue, and a maintainer sometimes replaces an outside PR with their own:

- Search by **changed function name** and by **`"#<issue>"`**: `gh pr list -R fonttools/fonttools --state all --search '<function> in:title,body'`, or without `gh`, `https://api.github.com/search/issues?q=repo:fonttools/fonttools+is:pr+<terms>`. A bare issue number matches any text containing it. Ignore closed PRs older than the issue.
- Main since the base: `git log --oneline "$BASE"..origin/main -S '<key identifier>' -- <touched files>`. Did main already change this code?
- A related open PR that touches the same lines: fetch it through git (`+pull/M/head:refs/pr/M`), then run `git merge-tree --write-tree refs/pr/N refs/pr/M`. A textual conflict is worth one line, and costs no API requests.
- The author's own adjacent PRs and issues (`--search 'author:<login>'`, around the PR's date). A sibling PR often names the issue that this one doesn't.
- Related earlier work that isn't a competitor, such as the PR that added the feature being fixed. Check whether it contradicts claims in the description ("nothing can produce X today").

**When a competitor addresses the same bug, review it too**, with the same steps and its own worktrees. Run its fails-without-fix check on its own base, and its tests merged into current main (`git merge-tree` and then `git checkout <tree> -- <paths>` in a worktree of main). Compare the PRs on correctness, root cause, tests and siblings. Being first isn't a merit. If main or a merged PR already fixes the bug, the review is short: say so, skip to step 8, and report.

Done when competitors are listed with one line each, or "none found".

### 3. Read the change and each touched file

Read new files whole. For any other file, read every touched function whole, then its callers, and enough of the rest to write the style line. Read a whole file when the change touches much of it or it is under about 500 lines. Find callers with `grep -rn '<name>' Lib/fontTools Tests Doc/source` (this also catches `__all__`, doctests and documentation). Read the **documented behaviour** of the input the code handles. When the change adds a `raise`, a validation or a new default, grep `Doc/source` for how that input is meant to be handled, including the formats that callers read (designspace rules lead to `Doc/source/designspaceLib/xml.rst`, feature files to the FEA spec).

For each file, note:

- **Area**: table code (`ttLib/tables/`), font compilers and builders (`feaLib`, `otlLib`, `fontBuilder`, `varLib`, `cffLib`, `colorLib`), font transformers (`subset`, `merge`, `varLib.instancer`, `scaleUpem`, `reorderGlyphs`), geometry (`pens`, `misc/bezierTools`, `cu2qu`, `qu2cu`, `misc/transform`), source formats (`ufoLib`, `designspaceLib`, `misc/plistlib`, `misc/filesystem`), CLI entry points (`main()`, `ttx`), Cython-compiled modules (step 4), tests, docs (`Doc/`, `README.rst`), build and CI (`setup.py`, `tox.ini`, `.github/`).
- **Style line**: naming case, test style (unittest or pytest), logging setup, typing or none. For a new file, write "new file".

Done when every touched file has an area and a style line, and every caller and the documented behaviour have been looked at.

### 4. Run the mechanical checks

**PR code is untrusted.** Running its tests executes it. Before running anything in PR mode, read the whole diff for code that runs at import or collection time outside the library: `conftest.py`, `setup.py`, `Tests/**/__init__.py`, `subprocess`, sockets or URLs, writes outside a temporary directory, encoded or obfuscated blobs. If the diff touches `setup.py`, `tox.ini`, `.github/` or a `conftest.py`, or anything looks off, ask the user before running it. Otherwise, run it only in the scratch worktrees.

**Environment.** A virtualenv in `$SCRATCH/venv`, created once and reused, with `pytest` and `requirements.txt`, plus one small venv per black version, `$SCRATCH/venv-black-<version>`, holding the version that `dev-requirements.txt` pins **at the base** (older bases pin older versions, and the wrong one reports untouched lines) (`uv venv` and `uv pip install`, or `python -m venv` and `pip`). fontTools is pure Python unless it is built with Cython, so tests run straight from a worktree:

```sh
cd "$SCRATCH/wt-$N-head" && PYTHONPATH=Lib "$SCRATCH/venv/bin/python" -m pytest -p no:randomly -q <paths>
```

Run what the environment allows. In the report, mark a check with nothing to check `n/a`, and a check that couldn't run `skipped (<reason>)`.

- **black**: run `"$SCRATCH/venv-black-<version>/bin/black" --check --diff <touched .py files>` in the head worktree, with the version pinned in the base's `dev-requirements.txt` (`grep '^black==' dev-requirements.txt`), because black versions format differently. If the head changes the pin, use the head's. CI's `lint` job runs `black --check --diff .`. This is the review comment maintainers write most often.
- **Focused tests on head**: the test module of every touched library module (`Tests/<package>/<module>_test.py`, or `Tests/<package>/` when unsure), every touched test file, and **the touched `Lib/` files themselves**, which collect their doctests (`setup.cfg` passes `--doctest-modules`). Any failure is Blocking. Rerun on the base to tell a new failure from a pre-existing one, which goes under **Outside this change**.
- **Fails without the fix**: copy the head's test files and test data into the base worktree, then run the new or changed tests there:
  ```sh
  git -C "$SCRATCH/wt-$N-base" checkout "refs/pr/$N" -- <test files and Tests/**/data paths>
  # run the tests …
  git -C "$SCRATCH/wt-$N-base" checkout HEAD -- <the same paths>    # restore modified files
  git -C "$SCRATCH/wt-$N-base" status --porcelain                    # then delete files the PR added, by literal path, until this is empty
  ```
  A bug fix needs at least one test that fails on the base **for a behavioural reason**. A test that fails on the base only because it imports a name the PR adds (an exception class, a helper) proves nothing yet. Stub the missing name in the base worktree, rerun, and record the behavioural result. An exception class gets an alias to the nearest existing class. A method or attribute is monkeypatched onto the base class from a small runner script, and a test's own `monkeypatch.setattr` on it needs `raising=False`. When the new name *is* the fix (a new `split…` function, a dispatch entry), stubbing it makes no sense. Show the base's behaviour with an end-to-end run instead, and rely on the mutation check below. When the touched module is compiled (see Cython below) and the bug concerns compiled behaviour, repeat this check on a compiled build. Record which tests fail on the base and which pass. A test that passes on both doesn't prove the fix (T-1).
- **Mutation check**: in the head worktree, delete or neutralise each non-trivial statement the PR adds, one at a time. That includes the wiring line that makes the fix reachable (a dispatch-table entry, a registration, a call site). Rerun the PR's tests after each change. If they still pass, that statement is untested (T-1 or T-2). Restore with `git -C <wt> checkout -- <file>`.
- **Wider tests**: run the test packages of the **callers** found in step 3, and the whole package when the change touches shared machinery (`otBase`, `otConverters`, `otData`, `ttFont`, `sstruct`, `psCharStrings`, `cffLib`, `subset`, `varLib.models`, `feaLib.builder`). Run all of `Tests/` when there's time. It takes about 4–7 minutes serially, or less with `pytest-xdist` (`-n auto`) if you install it into the venv. Compare any failures with the base.
- **Optional-deps grep**: `grep -nE '^(import|from) (lxml|fs|brotli|brotlicffi|zopfli|unicodedata2|scipy|munkres|sympy|uharfbuzz|skia|pathops|freetype|matplotlib|reportlab|cairo|ufoLib2|ufo2ft|glyphsLib)' <touched Lib files>`. A top-level import of an extra in a module that core code imports is Blocking (C-9). CI runs the suite without extras (the `py-cov-noextra` step in each `test` job). To reproduce that locally, use a second venv with only `pytest`.
- **Cython**: the compiled modules are listed as `Extension`s in `setup.py`: `cu2qu/cu2qu.py`, `qu2cu/qu2cu.py`, `misc/bezierTools.py`, `pens/momentsPen.py`, `varLib/iup.py`, `varLib/avar/_mapping.py`, `feaLib/lexer.py`. When the change touches one of them, check that its `@cython.locals` and `cython.declare` types still fit (an `int`-declared local can't hold `None`, a float or a large integer), and apply C-10. **Build and test compiled** whenever the issue or the PR's claim is about compiled behaviour (a segfault, a speed-up) or the change edits typed code:
  ```sh
  uv venv "$SCRATCH/venv-cython" && VIRTUAL_ENV="$SCRATCH/venv-cython" uv pip install cython pytest   # once
  cd <worktree> && FONTTOOLS_WITH_CYTHON=1 "$SCRATCH/venv-cython/bin/python" setup.py build_ext --inplace
  PYTHONPATH=Lib "$SCRATCH/venv-cython/bin/python" -c 'from fontTools.misc.bezierTools import COMPILED; print(COMPILED)'
  ```
  The built `.so` files shadow the `.py` files for every later run in that worktree, and they stop pytest from collecting the module's doctests. Build in a separate copy (`git -C "$SCRATCH/fonttools" archive <ref> | tar -x -C <empty dir>`), check `COMPILED`, and run only `Tests/` against it. Otherwise mark the check `skipped (untyped code, no compiled-behaviour claim)`.
- **CI** (PR mode): `gh pr checks N -R fonttools/fonttools`, or `commits/<headSHA>/check-runs`. A red job is Blocking (P-7). The jobs and what they mean:

  | check-run                | covers                                                            |
  |--------------------------|-------------------------------------------------------------------|
  | `lint`                   | black, `mypy` on the files in `mypy.ini`, the PyPI readme check   |
  | `test (3.x, <platform>)` | pytest with extras, then without extras (`py-cov-noextra`)        |
  | `test-cython`            | pytest with the Cython-compiled modules                           |
  | `test-pypy3`             | pytest on PyPy                                                    |
  | `codecov/*`              | coverage of the patch; informative, never Blocking alone          |

  Read failing logs with `gh run view <run-id> --log-failed`. Job logs need authentication. Without it, reproduce the failure locally (`black` for `lint`, the job's tests for the others) and say the log wasn't available. A first-time contributor's runs may be **awaiting approval**, which is not a failure.

Done when every check has a result, `n/a` or `skipped (<reason>)`.

### 5. Apply the rules

Read the rule files in full, once:

| When the change touches                         | Read                                          |
|-------------------------------------------------|-----------------------------------------------|
| any library code under `Lib/fontTools/`         | [RULES.md](RULES.md) and [STYLE.md](STYLE.md) |
| any test, or library code that should have one  | [TESTS.md](TESTS.md)                          |
| always, in step 8                               | [SUBMISSION.md](SUBMISSION.md)                |

Then walk every added or modified line against every rule in them. A **Grep** hint shows where to look. It is never a finding by itself.

Then do the two checks a maintainer does first:

- **Root cause.** Ask why the bug happened, not only where it crashed. A guard added where the error surfaces (`if offset < 0`, `if g in d`, a `try`/`except` around the failure, a non-finite check) often hides a wrong format string, a wrong type, unbounded recursion or a missing step elsewhere (C-1). Trace the bad value back to where it goes wrong, and test the PR against an input that reaches the cause without tripping the guard.
- **Siblings.** When the change fixes one member of a family, read the others: the other formats of a table or subtable, compile and decompile, `toXML` and `fromXML`, CFF and CFF2, COLRv0 and COLRv1, quadratic and cubic, `glyf` and `CFF` paths, horizontal and vertical metrics (`HVAR`/`VVAR`, `hmtx`/`vmtx`), the pen and its point-pen variant, the CLI and the API. A sibling the change should also have covered is a finding (C-2).

For a change above roughly 1,500 changed lines, when you can start subagents and aren't one yourself, split the files into groups and review each group in a parallel subagent. Hand each one the diff for its files, the style lines from step 3, the paths of the rule files, and the scratch layout. Step 7 still verifies every candidate they return.

Done when every rule has been considered against every touched file, and every sibling family has been read.

### 6. Try to break it

A plausible fix that passes its own test is the normal case. The review earns its keep by finding the input where the fix is still wrong. Before accepting a behavioural change, spend real effort on a counterexample, the way maintainers review:

- **Edge inputs**:
  - empty input: no glyphs, no contours, an empty lookup, an empty `FeatureList`, a rule with no substitutions;
  - one element;
  - the format's limits: 65535 glyphs, `Offset16` overflow, the `F2Dot14` range, 255 FDs;
  - the default location of a variable font, passed both implicitly (no location) and explicitly: `{"wght": 400}` normalises to an all-zero dict that is non-empty and therefore truthy, so `if location:` treats it as non-default. Also a non-default location, and sparse masters;
  - fonts with and without the optional table: `HVAR`, `GDEF`, `post` format 3, `STAT` without `fvar`.

  Note whether each input can come from a real font or source file. That sets the tier.
- **Round trip**: compile → decompile → compile, and `ttx` dump → compile → dump, on a font from `Tests/**/data` that exercises the code. Compare the outputs of base and head. Any difference the PR doesn't intend is a finding. An intended one goes under **Needs a maintainer decision**.
- **Consumer behaviour**: for layout, shaping or outline changes, check what a renderer would do. Shape with `uharfbuzz` (`hb.shape` on the base and head fonts), draw with a pen, and compare. Check that the subsetter and `ttx` accept the output. Don't stop at the issue's own example: build inputs that stress the interaction the change touches. For anything that merges, splits, reorders or compacts lookups or subtables, these are:
  - pairs whose second value record is nonzero (`ValueFormat2` makes PairPos consume the second glyph, so it blocks the next pair: `pos a b <…>; pos b c -30;` shaped as `abc`);
  - overlapping coverage and class definitions across rules;
  - explicit `subtable;` breaks and extension lookups;
  - the order in which lookups and subtables apply (the first match wins).
- **Complexity**: look for loops that became quadratic, unbounded recursion, and allocations that grow with the input. An untrusted font can make the worst case the common case.

How to run counterexamples:
- Run them as small Python scripts against the head worktree, and against the base for comparison. Select the worktree with `PYTHONPATH`, never together with `python -I` or `-E`, which ignore it and silently load the venv's installed fontTools. Have every script print `fontTools.__file__` (and `COMPILED` for compiled modules) first.
- Give each case a timeout (`signal.alarm`, or `timeout 60`). If the issue's own reproducer takes minutes, find a smaller input that reaches the same code path, and run the full one once at most.
- Run each case in its own subprocess when compiled code can segfault.
- Print with `flush=True`, and don't pipe output through filters that hide progress.
- When something runs in the background, wait on a sentinel file it writes when done, not on `pgrep -f <pattern>` (which matches the waiting command itself and never ends).
- When measuring speed, interleave base and head rounds, report the minimum, and note the machine load. Differences under about 20% are noise on a shared machine.

For a change that only edits a default list or setting, check the opt-out (can a user get the old behaviour back?), the cost in output size, and what HarfBuzz (`hb-subset`) and other implementations do by default.

A counterexample that shows Blocking behaviour (see Tiers) is a Blocking finding. In the Evidence line, say which sub-checks don't apply to this change and why (a validation-only change needs no round trip), and what you tried when nothing failed.

### 7. Verify every finding

For each candidate, reopen the exact line and confirm all four:

1. The change added or modified the line, made it wrong, or claims to fix the behaviour at that line.
2. No **Not when** clause of the rule applies.
3. For a naming or layout rule, the file doesn't already consistently do the same thing.
4. For a Blocking finding, the failure is demonstrated: by a failing test, a counterexample script, a CI log, or a quote from the spec or documentation that the code contradicts.

Every `suggestion` block, and every fix proposed for a Blocking finding, is applied in the head worktree first. Rerun the tests and the counterexamples, then revert. A suggestion that is never tried can be wrong in exactly the way the finding is about.

A finding with no line (most submission rules) takes checks 2 and 4 only. Drop any candidate that fails checks 1–3. If a Blocking candidate fails check 4, demote it to Tidy if a maintainer would still ask for it, and drop it otherwise. A survivor that is only taste is a Nit or nothing.

### 8. Check the submission

Read [SUBMISSION.md](SUBMISSION.md) and apply it to the PR title, the description, the commit messages, the linked issue, and the competing work. In working-tree mode with no commits yet, put the submission reminders in the report instead.

### 9. Report

```
## fontTools review: <PR #N title | range | paths>

**Verdict: <verdict>** — <one line on why; name any maintainer decision>

Evidence: black ✓ · focused tests ✓ (<paths>: 71 passed) · fails without fix ✓ (2 of 2 new tests fail on base) · wider tests ✓ (<packages>: 2112 passed) · optional-deps grep n/a · cython skipped (untyped code) · CI ✓ (or: awaiting approval / lint ✗) · merges into main ✓ · counterexamples: <what was tried, and which sub-checks don't apply>
Competing work: <#M (state): one line on how it differs | none found>

### Blocking
- `Lib/fontTools/<module>.py:123` [C-4] `<offending code>` raises `IndexError` on a font whose … → <fix, or a ```suggestion block>

### Tidy
- ...

### Nits
- ...

### Needs a maintainer decision
- ...

### Submission
- ...

### Comparison (only when step 2 found a competitor)
| aspect            | #N | #M |
|-------------------|----|----|
| root cause        |    |    |
| fails without fix |    |    |
| ...               |    |    |

### Outside this change
- `Lib/fontTools/...:456` (untouched) ...

Scripts: <path to the counterexample scripts and their output, when they are longer than a few lines>

<one line: counts per tier and the single most important fix>
```

The verdict comes first, because the reader is triaging. It is one of:

- **Ready to merge**: Nits or nothing.
- **Merge after small fixes**: Tidy findings only.
- **Needs work**: at least one Blocking finding.
- **Duplicate of #M** or **Superseded by #M**: another PR or commit covers this. Write **Duplicate of #M (after #M's fixes)** when the better competitor still needs work.
- **Out of scope** (C-12).

Items under **Needs a maintainer decision** don't lower the verdict, but name them in the verdict line.

Each finding has:
- `path:line`;
- a rule ID (several when one line breaks several rules, most specific first);
- the offending code, quoted;
- a concrete fix;
- a counterexample, when one exists;
- for a small fix to a line inside the diff, a GitHub ```` ```suggestion ```` block (GitHub can't apply one anywhere else; use a plain code block there);
- "(already requested by @name)" when a maintainer asked for it first.

Within each section, order findings by file, then by line. A rule hit many times in one file is one finding: give the first line, the count and the range. A long counterexample goes in a script file under the **Scripts** path, and the finding keeps a one-line result or a small table. Leave out sections with no findings. A review with no findings says so in one line. **Outside this change** lists a few pre-existing problems spotted in untouched code. They aren't findings and aren't counted.

Before finishing, remove the scratch worktrees (`git -C "$SCRATCH/fonttools" worktree remove --force` with each literal worktree path). Keep the clone and the venvs for the next review.

### 10. Offer the report for GitHub

End the report with a one-line offer of the follow-ups that fit the mode: in every mode, the report as Markdown source to paste into a GitHub comment; in PR mode, posting it to the PR directly.

- **Markdown source**: on request, repeat the report unchanged as raw Markdown in one fenced code block tagged `markdown`, with nothing else inside the block. Open and close it with a fence longer than any fence inside the report (four backticks when a finding contains a code block), so the inner fences survive the paste.
- **Post to the PR**: only on the user's explicit request. Choosing it from the offer counts. Show the exact text first and wait for confirmation. Then post a comment review with `gh pr review N -R fonttools/fonttools --comment --body-file <file>`, or inline comments through `gh api repos/fonttools/fonttools/pulls/N/reviews`. Approving, requesting changes or closing each needs its own explicit request.
  Write the comment the way fontTools maintainers do: thank the contributor, be short and specific, give the reproducer, and put small fixes in `suggestion` blocks. Leave out the Evidence line, the **Needs a maintainer decision** section and anything a maintainer already asked for. Those are for the maintainer, not the contributor. Don't add AI credit lines or tool advertising to the comment.
