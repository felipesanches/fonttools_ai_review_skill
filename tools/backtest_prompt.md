# Backtest prompt (template)

Fill in per PR and give to one agent each: `{N}` the PR number, `{CUTOFF}` and
`{CUTOFF_DATE}` its cutoff (time and date, from `backtest_prep.py`), `{SKILL}` the redacted
skill copy (from `redact_skill.py`), `{OUT}` the backtest directory holding `{N}.input.md`
(from `backtest_input.py`), `{SCRATCH}` the scratch directory holding the fonttools clone.

---

You are backtesting a code-review skill on a fontTools pull request whose outcome is already
known. Your review must be BLIND: produce what the skill would have said at the moment the
contributor submitted the PR, before any maintainer feedback.

Skill: the copy at {SKILL}/. Read its SKILL.md and the rule files it points to, and follow
SKILL.md as written, in PR mode, for fonttools/fonttools PR #{N}, with the substitutions
below. Do not read any other copy of the skill (for example under ~/.claude/skills/), and do
not invoke the Skill tool: those copies differ from yours on purpose.

Blindness rules (strict):
- The PR head is `refs/bt/{N}/head` and "origin/main" is `refs/bt/{N}/main`, in the clone
  {SCRATCH}/fonttools; the base is `BASE=$(git merge-base refs/bt/{N}/main refs/bt/{N}/head)`.
  Use them wherever the skill says refs/pr/N or origin/main. Do not fetch, and do not look
  at refs/pr/{N}, origin/main or any commit not reachable from those two refs.
- PR title and description: read ONLY {OUT}/{N}.input.md (the text as submitted). Do not
  read the PR on GitHub at all: no conversation, reviews, review comments, commits list,
  state, merge status, check-runs or web page.
- Linked issues: `gh api repos/<owner>/<repo>/issues/<n>` and `.../issues/<n>/comments`,
  in the repository the reference points to (a bare `#n` is fonttools/fonttools). Ignore
  every comment dated after {CUTOFF}, and the issue's state.
- Competing work: `gh pr list -R fonttools/fonttools --state all --search '<terms> created:<={CUTOFF_DATE}' --json number,title,createdAt`,
  keep only createdAt before {CUTOFF}, and drop any PR whose title starts with "Revert" or
  that mentions #{N}: those exist because of the outcome. For the PRs you keep, use the
  title and the code (fetch `pull/<n>/head` into the clone only if you need the diff); a
  body read from the API today may have been edited after {CUTOFF}, so ignore any text in
  it that describes later events.
- Do not read anything in {OUT}/ except {N}.input.md and your own output paths. The other
  files there contain outcomes.
- CI: mark it `skipped (backtest)`; reproduce black locally.

Environment:
- SCRATCH={SCRATCH}; a shared venv at $SCRATCH/venv with pytest, pytest-randomly and the
  base's requirements.txt. black: use the version pinned in the BASE worktree's
  dev-requirements.txt, in $SCRATCH/venv-black-<version> (reuse it, or create it with
  `uv venv` + `uv pip install black==<version>`). If another agent is creating the same venv
  at the same moment, wait and retry.
- Worktrees: $SCRATCH/wt-bt{N}-head and $SCRATCH/wt-bt{N}-base. Other agents may share the
  clone: on a git lock error, wait a few seconds and retry; never touch other worktrees. A
  Cython build, if needed, goes in $SCRATCH/venv-cython-bt{N} and an archive copy.
- Run Python against a worktree with PYTHONPATH=Lib and WITHOUT -I or -E; every script
  prints fontTools.__file__ first. Give each counterexample a timeout. Wait for background
  runs with a sentinel file, never `pgrep -f`.
- Keep all scratch under $SCRATCH. Every variable in a deletion path is written "${VAR:?}",
  or use literal absolute paths.
- Do not post, comment or push. Do not commit.
- Markdown tables you write use space-padded, aligned columns.

Deliverables:
1. The report in the skill's step 9 format at {OUT}/{N}.md; scripts under
   {OUT}/{N}-scripts/ with a README saying what each one answers and how to run it.
2. Final message: the verdict line; every finding as one line (tier, rule, path:line, gist);
   any friction with the skill instructions (step or rule, concrete fix). Remove your
   worktrees at the end.
