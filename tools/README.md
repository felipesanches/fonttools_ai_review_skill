# tools: maintaining the skill

Two jobs need tooling: **updating the rules** from what maintainers say in review, and
**measuring** whether a change to the skill makes its reviews better or worse. Each script's
header comment says what it answers and how to run it, and the ones marked *gh* need an
authenticated `gh` (read-only is enough).

Keep corpora and backtest runs outside the repository: they're regenerable, and backtest
outputs contain outcomes that later blind runs must not see. The examples use

```sh
SCRATCH="${TMPDIR:-/tmp}/fonttools-review"
[ -d "$SCRATCH/fonttools" ] || git clone https://github.com/fonttools/fonttools.git "$SCRATCH/fonttools"
```

| script                | question it answers                                                                           |
|-----------------------|-----------------------------------------------------------------------------------------------|
| `fetch_api.sh`        | raw API data: maintainer review comments, conversation comments, the last 500 PRs             |
| `compact_comments.py` | which of those comments are maintainers reviewing other people's PRs? (JSONL corpus)          |
| `fetch_more.sh`       | *gh*: review summaries on outside PRs, and older conversation comments                        |
| `compact_more.py`     | the same compaction for `fetch_more.sh` output                                                |
| `backtest_prep.py`    | *gh*: which head did the contributor submit before any maintainer feedback, and on what main? |
| `backtest_input.py`   | *gh*: what title and description did the contributor submit, before review edits?             |
| `redact_skill.py`     | a copy of the skill without the sentences that cite the PR under test                         |
| `backtest_truth.py`   | *gh*: what did the maintainers actually say, push and decide?                                 |
| `backtest_prompt.md`  | the instructions for one blind review agent                                                   |

"Maintainer" means GitHub `author_association` MEMBER, OWNER or COLLABORATOR.

## Updating the rules

```sh
tools/fetch_api.sh "$SCRATCH/api"                       # ~21 requests; works without gh
tools/compact_comments.py "$SCRATCH/api" "$SCRATCH/corpus"
tools/fetch_more.sh "$SCRATCH/corpus" "$SCRATCH/api-more"   # gh; ~330 requests
tools/compact_more.py "$SCRATCH/api-more" "$SCRATCH/corpus"
```

The corpus holds `pulls.jsonl`, `review_comments.jsonl`, `issue_comments.jsonl`,
`review_summaries.jsonl` and `older_issue_comments.jsonl`. Read the new maintainer comments
and look for requests that recur, or that a rule gets wrong. When you add or change a rule:

- give it a **Source**: the PRs (`#n`) where a maintainer asked for it, or the commit where
  one applied it. Check each citation against the comment itself before committing; a
  citation from memory is often off by one PR;
- give it a **Not when** for the cases where maintainers accepted the opposite;
- keep its default tier honest: Blocking only for what maintainers block on;
- bump the version in the top-level `README.md`.

## Measuring a change: blind backtests

A backtest reviews resolved PRs as they were when submitted and compares the verdict and
findings with what the maintainers then said. Run it before and after a change to the skill.

1. **Choose PRs.** Resolved outside PRs where a maintainer asked for changes, plus a few
   controls merged as submitted. Prefer PRs the rule files don't cite
   (`grep -rn '#<n>\b' fonttools-review/`); for cited ones, step 3 removes the citations.
2. **Pin and extract the inputs:**

   ```sh
   BT="$SCRATCH/backtest-$(date +%Y%m%d)"; mkdir -p "$BT"
   tools/backtest_prep.py "$SCRATCH/fonttools" 4267 4182 4137 > "$BT/inputs.jsonl"
   tools/backtest_input.py "$BT/inputs.jsonl" "$BT"
   ```

   `backtest_prep.py` creates `refs/bt/<n>/head` and `refs/bt/<n>/main` in the clone and
   prints one JSON line per PR with its `cutoff` (the first maintainer comment or review).
   If it warns that the author force-pushed after the cutoff, check that the head it chose
   is the SHA the maintainer reviewed.
3. **Redact the skill**, once per PR:
   `tools/redact_skill.py fonttools-review "$SCRATCH/skill-bt<n>" <n>`.
4. **Run one agent per PR** with `backtest_prompt.md`, its placeholders filled in
   (`{CUTOFF_DATE}` is the date part of `cutoff`). The agents write `$BT/<n>.md` and
   `$BT/<n>-scripts/`.
5. **Only then collect the ground truth:**
   `tools/backtest_truth.py "$SCRATCH/fonttools" 4267 4182 4137 > "$BT/truth.md"`.
6. **Score** each PR: the maintainers' outcome, the skill's verdict, the maintainer points
   caught, missed and half-caught, and the findings beyond what the maintainers said (check
   each of those: some are real bugs, some are noise). Read the agents' "friction" notes too:
   they are the cheapest source of fixes to SKILL.md.

A blind review costs roughly 90–150k tokens and 6–30 minutes. Eight PRs are enough to show
a regression in recall or strictness, not to give a rate.
