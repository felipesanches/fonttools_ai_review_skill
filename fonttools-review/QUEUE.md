# fontTools review: queue mode

`/fonttools-review queue` triages the open pull requests instead of reviewing one. It answers the maintainer's first question, "which of these deserves my time first, and which can be closed?", without reviewing any code in depth. Then run the full review on the PRs it puts at the top.

Queue mode reads GitHub only. It runs no PR code and posts nothing.

## Steps

### 1. Fetch the queue

`gh pr list -R fonttools/fonttools --state open --limit 200 --json number,title,author,authorAssociation,createdAt,updatedAt,isDraft,additions,deletions,changedFiles,files,body,closingIssuesReferences,reviewDecision,mergeable,statusCheckRollup,labels`

Without `gh` authentication, use `curl -s 'https://api.github.com/repos/fonttools/fonttools/pulls?state=open&per_page=100&page=N'`. That gives no CI or mergeability information: mark those columns `?`, and spend the hourly budget of 60 requests on the top candidates only (`/commits/<sha>/check-runs`).

Leave out PRs opened by maintainers (`authorAssociation` OWNER, MEMBER or COLLABORATOR) and bots (dependabot) unless the user asks for them. They aren't waiting on review in the same way.

### 2. Group by what they fix

For each PR, collect the issues it references: `closingIssuesReferences`, plus `#N` and `issues/N` in the title and body. Also note the main library file it touches (the largest `Lib/fontTools/` file in `files`). Group PRs that share an issue or the same main file and function. A group of more than one is a **competition**: several PRs for one bug. Check whether `main` already fixed it: `git log origin/main --oneline --since=<oldest PR date> -- <main file>` in a scratch clone, and the referenced issue's state (`gh api repos/fonttools/fonttools/issues/N --jq '.state, .closed_at'`; `gh issue view` fails on this repository). The issue's timeline (`issues/N/timeline`) shows what closed it. A closed issue with an open PR usually means the PR is stale.

A series from one author that touches one issue in several separate PRs (one fix per PR) is not a competition. List it as a series.

### 3. Classify each PR

Use only cheap signals, and say which ones you used:

| class              | signals                                                                                                                                  |
|--------------------|------------------------------------------------------------------------------------------------------------------------------------------|
| **Stale**          | referenced issue closed by another PR, or `main` changed the same lines since the PR's base and the PR conflicts                          |
| **Competing**      | another open PR for the same issue: list both, and run the full review on both before choosing                                           |
| **Blocked on CI**  | a red check; give the job name. `lint` alone means black (S-1), which is a one-command fix                                               |
| **Needs decision** | touches `ttx` output expectations, adds a table module, a dependency, a CLI option or public API (C-6, C-7, C-9, C-12)                   |
| **Out of scope**   | legacy or proprietary formats, typing or refactoring campaigns, CI overhauls nobody asked for (C-12)                                      |
| **Ready to review** | CI green or awaiting approval, mergeable, touches `Lib/` with a matching test change in `Tests/`, under ~300 changed lines               |
| **Large**          | more than ~500 changed lines, or more than ~10 files; review cost is the main concern                                                     |
| **No test**        | changes `Lib/fontTools/` but no file under `Tests/`; likely to fail T-1                                                                  |

A PR can carry more than one class.

### 4. Report

```
## fontTools PR queue — <date>, <n> open outside PRs (<m> excluded: maintainers, bots, drafts)

### Competing (<k> groups)
- #4166 (issue): #4472 by @a (+20 −0, CI ✓, has test) vs #4180 by @b (+47 −6, CI ?, has test) → review both; #4472 is the smaller diff

### Stale
- #4302 — issue #4301 closed by #4491 on 2026-12-02

### Ready to review (oldest first)
| PR    | title                                             | +/−      | tests | CI | age  |
|-------|---------------------------------------------------|----------|-------|----|------|
| #4435 | [ttLib] …                                         | +40 −3   | ✓     | ✓  | 15 d |

### Blocked on CI / Needs decision / Out of scope / Large / No test
- …

### Authors with many open PRs
| author    | open | oldest | merged since 2026-06 | closed unmerged since 2026-06 |
|-----------|------|--------|----------------------|-------------------------------|
| @example  | 19   | 40 d   | 6                    | 4                             |

<one line: what to review first and why>
```

Pad table columns to the widest cell, so the raw Markdown stays aligned. An author's merged-to-closed ratio shows how much of their work has needed a maintainer's rewrite. Report it as a fact, without characterising the person.

End with the offer: the full review (SKILL.md) of the top PR, or of both sides of a competition.
