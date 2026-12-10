# fontTools review rules: submission

Read in step 8 of SKILL.md, for the PR title and description, the commit messages, the linked issue, and the competing work found in step 2. The legend, tiers and source notation are described at the top of [RULES.md](RULES.md). The calibration in [SKILL.md](SKILL.md) governs every rule.

## P. Submission

### P-1 Title and commit messages · Nit
PRs are usually squash-merged, and the PR title becomes the commit subject on `main`, followed by ` (#N)`. The convention, visible throughout `git log`, is a bracketed module or tool name followed by an imperative sentence that says what changes: `[subset] Don't decompile layout tables that are going to be dropped`, `[CFF2ToCFF] Select a CFF-compatible FDSelect format on downgrade`, `[varLib.iup] Find the circular IUP solution in linear time`. The tag is the package or module as users know it (`[ttLib]`, `[feaLib]`, `[varLib.instancer]`, `[cmap]`, `[glyf]`, `[ci]`, `[setup.py]`). Several areas are comma-separated or joined with `/` (`[feaLib/otlLib]`). The sentence names the behaviour, not the file or the issue number ("Fix #4166" says nothing). Commit bodies explain why and what, wrapped at about 72 columns, as maintainers write them. The convention isn't absolute: maintainers' own merges sometimes use `featureVars: …` or a plain sentence (#4234). A title that names the module and the behaviour is fine without brackets. GitHub's default messages ("Update bezierTools.py") and titles that only cite an issue are Tidy.
- Check: `git log --format=%s -20 origin/main` for live examples of the convention
- Source: repo: `git log` of fonttools/fonttools (e.g. 8851c4bab, a25db2c5f, 1ca17320b)

### P-2 Description: why, what, evidence, and honesty · Tidy
The description says which issue it addresses, what the cause was, what the change does, and how it was tested. It's written for a maintainer with five minutes: short, specific, true. It stays in sync with the code. After review changes, update the description, which otherwise "still describes the previous" approach (#4260). When the issue already proposed a fix, the PR says why it differs ("Can you explain why this fix is preferable to the one I proposed in the issue?", #4482). When the author knows of a competing PR for the same issue, the description names it and says how this one differs (P-4). Every factual claim (that a test fails on main, that output is unchanged, that something is faster) is backed by something the reviewer can rerun. A claim the diff doesn't support (a test said to fail on main that passes there, output said to be unchanged that changes) is also a finding under the rule it concerns (T-1, C-6), at that rule's tier. Templated sections ("Summary / Changes / Test plan / Root cause") are acceptable when they are short and accurate, and a finding (Tidy) when they pad or overclaim.
- Source: #4260, #4482

### P-3 One thing per PR · Tidy
A PR is about one change. Unrelated fixes, refactors and formatting go in separate PRs ("this should arguably go into a separate PR", #3876; "I recommend to make a separate PR for changes other than type annotations", #3826; "the swapping of GSUB and MATH closure order should arguably go to a separate PR", #3395). A change to a core path that the title doesn't mention gets "why this change? The PR title and description only mention the merge tool" (#3830). No reformatting of untouched code, including black-version churn (S-1). No editor settings or build output.
- Grep: hunks in files outside the PR's stated area; whitespace-only hunks; `.vscode/`, `.idea/`, `*.egg-info`, `build/`, `dist/` in the file list
- Source: #3876, #3826, #3395, #3830, #3853

### P-4 Not a duplicate · Blocking
Step 2 of SKILL.md searches for other PRs and commits that address the same issue. If one exists, the PR must be clearly better (root cause, siblings, tests) or it is a duplicate. Maintainers close duplicates with a pointer ("Duplicate of #4125, which I've just merged", #4133; "Already part of #3952", #3954; "Closing as a duplicate of #4278, which retains the original commit and tests", #4277). If a maintainer has already replaced a PR with their own version that carries the contributor's commit forward ("Superseded by #4383, which carries your original commit forward", #4359; also #4355, #4361, #4330), the original is done. When the review finds the same issue addressed twice, compare the two in the report and recommend one. Being first isn't a merit.

The maintainers want legitimate PRs to stay open even when they can't review them yet ("I think we prefer this legit PRs to be open, even if we take some time to get to them", #4435). A slow review is not a reason for a contributor to close and reopen, or to open a second PR.
- Source: #4133, #3954, #4277, #4359, #4355, #4361, #4330, #4435

### P-5 Issue references · Tidy
`Fixes #N` and `Closes #N` in a commit message or PR body auto-close the issue on merge, so use them only when the PR fixes the whole issue: check by running the issue's own reproducer on head. For a partial fix, write "Part of #N" or "Closes part of #N" ("May I suggest you remove that 'Fixes' verb from the commit message", #4108). A `Fixes` keyword on a partial fix is the finding; whether the issue should stay open is a maintainer decision. A PR that needs no issue (a typo, a one-line fix) doesn't need one invented. A large feature or behaviour change is discussed in an issue or discussion first ("please open a discussion or issue where you can explain what the benefits are", #3868).
- Grep: `\b(Fix(es|ed)?|Close[sd]?|Resolve[sd]?) #\d+` in commits and body
- Source: #4108, #3868

### P-6 README credits · Tidy
New contributors aren't added to the README's **Copyrights** section ("We don't normally add individual copyright notices for new contributors", #4342). The **Acknowledgments** list, when someone adds themselves, uses their real name and keeps the list sorted by surname ("maybe you could use your real name (sorted by surname like the others) here?", #4216). Adding yourself is optional, and maintainers don't ask for it, although CONTRIBUTING.md mentions it.
- Grep: added lines under `Copyrights` or `Acknowledgments` in `README.rst`
- Source: #4342, #4216, repo: CONTRIBUTING.md

### P-7 CI green and mergeable · Blocking
All CI jobs pass: `lint` (black and `mypy`, plus the `package_readme` check), `test` on CPython 3.11 to 3.15 on Linux and the latest stable on macOS and Windows, both with and without extras, `test-cython`, and `test-pypy3`. A red job is Blocking. Report its failing line, and whether main has the same failure. Maintainers sometimes tell contributors that a failure is pre-existing ("if you rebase or merge origin/main, the flaky tests should fix themselves", #4109). Conflicts with main are resolved by the contributor ("Please resolve the test conflicts", #4411). A first-time contributor's workflows wait for a maintainer's approval. Mark these "awaiting approval", which is not a failure. Automated review bots that the maintainers didn't enable (Copilot reviewing on the contributor's account) add noise to the thread ("can you make this Copilot thing stop?", #4318). Point this out as a Nit.
- Source: #4109, #4411, #4516, #4318, repo: .github/workflows/test.yml

### P-8 Tool disclosure and authorship · Nit
fontTools has no written policy on AI-assisted contributions, and its maintainers use AI tools in their own commits (`Assisted-by: OpenAI Codex`, `Co-authored-by: Claude …`). AI assistance is therefore never a finding by itself. What maintainers do care about:
- The contributor answers review questions about the change themselves and with specifics. A reply that misreads the code or the question is the real problem.
- An `Assisted-by:` or `Co-authored-by:` trailer naming the tool is a courtesy that matches the maintainers' own practice. Suggest it (Nit) when the PR or its commits show tool involvement without one. Never require it.
- Volume matters more than provenance. A contributor with many open PRs should finish or withdraw them rather than open more. Report the author's open-PR count in queue mode (QUEUE.md), not as a finding against one PR.
- Source: repo: `git log --grep=Assisted-by` on fonttools/fonttools (192 commits by Behdad Esfahbod with `Assisted-by: OpenAI Codex` as of 2026-12-10, e.g. b6697ee6d; about 70 of his with `Co-authored-by: Claude …`; outside contributors' too, e.g. 8851c4bab); #4203 ("what is driving all these recent contributions of yours?")

### P-9 Release notes are not the contributor's job · Nit
NEWS.rst is written by the release manager at release time ("Update NEWS.rst [skip ci]" commits), from the merged PR titles. A PR doesn't need to touch it, and an entry that does land is edited then. That's why the title (P-1) matters. Version bumps (`bump2version`, `setup.cfg`, `Lib/fontTools/__init__.py`) are made only by the release manager.
- Grep: changes to `NEWS.rst`, `version =` in `setup.cfg`, `__version__` in `Lib/fontTools/__init__.py`
- Source: repo: `git log -- NEWS.rst`

### P-10 Security problems go through SECURITY.md · Needs a maintainer decision
A PR that fixes an exploitable bug reachable from untrusted input (a path traversal, an arbitrary file write, memory exhaustion from a small font) discloses it publicly. `SECURITY.md` asks for private reports, and maintainers have fixed such bugs through private security advisories (b443106d8, "Merge commit from fork"). Don't make this a finding against the contributor. List it under **Needs a maintainer decision**, so a maintainer can choose whether to handle it as an advisory. Never repeat exploit details in a public review comment.
- Source: repo: SECURITY.md; b443106d8, bac92b6c6
