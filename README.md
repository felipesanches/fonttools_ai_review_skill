# fonttools-review: an AI code-review skill for fontTools

Version 0.5 (December 10, 2026).

`fonttools-review` is a skill for coding agents (Claude Code, Codex) that reviews changes to
[fontTools](https://github.com/fonttools/fonttools) the way its maintainers do, and triages
the queue of open pull requests.

fontTools receives many more outside pull requests than it used to, most of them valid and
many written with AI tools. Reviewing them takes maintainers' time, and the reviews keep
asking the same things. This skill does that work first: it checks that the new test fails
without the fix, looks for the cause and for sibling code paths with the same bug, tries to
break the change, searches for competing pull requests, and ends with a verdict a
maintainer can act on in a minute.

**This is not an official fontTools project.** Passing this review doesn't mean a pull
request will be accepted.

## Install

```sh
git clone https://github.com/felipesanches/fonttools_ai_review_skill.git
cd fonttools_ai_review_skill
ln -s "$PWD/fonttools-review" ~/.claude/skills/fonttools-review   # Claude Code
ln -s "$PWD/fonttools-review" ~/.codex/skills/fonttools-review    # Codex
```

Copying the `fonttools-review` folder instead of linking it works too. On Windows, Claude
Code's skills directory is `C:\Users\<your username>\.claude\skills`.

Requirements: `git` 2.38 or later, Python 3.11 or later, and preferably an authenticated
[`gh`](https://cli.github.com/) (read-only is enough). `uv` makes the virtualenvs faster to
create but isn't required.

## Use

| command                                  | what it does                                                        |
|------------------------------------------|---------------------------------------------------------------------|
| `/fonttools-review 4472`                 | review fonttools/fonttools PR #4472 (a number or a URL)             |
| `/fonttools-review main..my-branch`      | review a commit range in a local fontTools checkout                 |
| `/fonttools-review Lib/fontTools/subset` | review uncommitted changes under a path, before you open a PR       |
| `/fonttools-review queue`                | triage the open PRs: competing PRs, stale ones, CI state, readiness |

The agent can also pick the skill up by itself when asked to review a fontTools change.

A review starts with a verdict (**Ready to merge**, **Merge after small fixes**, **Needs
work**, **Duplicate of #M**, **Out of scope**), then the findings by tier (Blocking, Tidy,
Nit), the questions that are the maintainers' to decide, and the evidence: which checks ran
and what they showed. Every finding cites a rule, and every rule cites the fontTools pull
requests where a maintainer asked for it. At the end the agent offers the report as Markdown
for a GitHub comment; it posts to GitHub only when you explicitly ask, and shows the text
first.

The review works in a scratch clone, `${TMPDIR:-/tmp}/fonttools-review`, never in your
checkout. It keeps the clone and its virtualenvs between reviews. PR code is untrusted: the
skill reads the whole diff before running any of it, and asks you first when the PR touches
`setup.py`, `tox.ini`, CI or a `conftest.py`. Without `gh` authentication GitHub allows 60
API requests an hour, enough for a review but not for queue mode on a long queue. A full
review takes roughly 90–150k tokens and 5–30 minutes.

## Files

| file                             | what it holds                                                                              |
|----------------------------------|--------------------------------------------------------------------------------------------|
| `fonttools-review/SKILL.md`      | calibration, the review steps, the report format                                           |
| `fonttools-review/RULES.md`      | correctness, API, dependency and scope rules (C-1 … C-12)                                  |
| `fonttools-review/STYLE.md`      | black, naming, logging, comments, error messages, typing, docs (S-1 … S-9)                 |
| `fonttools-review/TESTS.md`      | regression tests and test quality (T-1 … T-6)                                              |
| `fonttools-review/SUBMISSION.md` | title, description, scope, duplicates, CI, credits, tool disclosure, security (P-1 … P-10) |
| `fonttools-review/QUEUE.md`      | queue triage mode                                                                          |
| `tools/`                         | scripts to update the rules from maintainers' comments and to backtest the skill           |

## How it was built, and how well it works

The rules come from about 3,600 maintainer comments on fontTools pull requests (2022–2026),
from the repository's CI and tooling, and from its commit conventions. The skill was then
tested blind on resolved pull requests: each review saw the PR as first submitted, with any
rule citing that PR removed, and was compared with what the maintainers actually said. On a
held-out set of eight PRs it found the maintainers' main point on five of the six that got
feedback and half of it on the sixth, missed three nits, and was one notch stricter than the
maintainers on the two that were merged as submitted. It also found a regression the
maintainers had missed. Eight PRs show tendencies, not rates.

The git history keeps each version of the skill with the lessons that produced it.
[`tools/README.md`](tools/README.md) explains how to update the rules and how to rerun the
backtest after changing the skill.

## License

MIT, the same as fontTools; see [LICENSE](LICENSE). Quotations of review comments belong to
their authors.
