#!/usr/bin/env python3
"""Prepare blind backtest inputs: for each PR, the head the contributor submitted before
any maintainer feedback, and the last main commit before that moment.

Question it answers: what would the skill have said before the maintainers spoke, so its
findings can be compared with what they actually asked for?

Usage: backtest_prep.py <fonttools-clone> <PR> [<PR> ...]   (needs authenticated gh)
For each PR: fetches pull/N/head, creates refs/bt/N/head (the last commit of the
leading run by the PR author dated before the first maintainer comment or review) and refs/bt/N/main (the parent of the
PR's first commit, i.e. the main it was written against), and prints a JSON line with both SHAs, the
cutoff time and the linked issue numbers.
"""
import json, re, subprocess, sys
M = {"MEMBER", "OWNER", "COLLABORATOR"}
clone, prs = sys.argv[1], sys.argv[2:]
def gh(path):
    # one page per element, to keep the loops below simple (old gh has no --slurp)
    out = subprocess.check_output(["gh", "api", "--paginate", "--jq", ".[]", path], text=True)
    return [[json.loads(l) for l in out.splitlines() if l.strip()]]
def git(*a):
    return subprocess.check_output(["git", "-C", clone, *a], text=True).strip()
git("fetch", "-q", "origin", "main")
for n in prs:
    pr = json.loads(subprocess.check_output(["gh", "api", f"repos/fonttools/fonttools/pulls/{n}"]))
    times = []
    for page in gh(f"repos/fonttools/fonttools/issues/{n}/comments?per_page=100"):
        times += [c["created_at"] for c in page if c["author_association"] in M]
    for page in gh(f"repos/fonttools/fonttools/pulls/{n}/comments?per_page=100"):
        times += [c["created_at"] for c in page if c["author_association"] in M]
    for page in gh(f"repos/fonttools/fonttools/pulls/{n}/reviews?per_page=100"):
        times += [r["submitted_at"] for r in page if r["author_association"] in M and r.get("submitted_at")]
    cutoff = min(times) if times else (pr["merged_at"] or pr["closed_at"])
    if not cutoff:
        print(json.dumps(dict(pr=int(n), error="open and no maintainer feedback yet: nothing to score against")), file=sys.stderr)
        continue
    commits = [c for page in gh(f"repos/fonttools/fonttools/pulls/{n}/commits?per_page=100") for c in page]
    author = pr["user"]["login"]
    # Stop at the first commit not by the PR author (maintainers push follow-ups to the
    # branch, sometimes before they comment) or dated after the first maintainer feedback.
    before = []
    for c in commits:
        login = (c.get("author") or {}).get("login")
        if login != author or c["commit"]["committer"]["date"] >= cutoff:
            break
        before.append(c)
    before = before or commits[:1]
    head = before[-1]["sha"]
    # A force-push after the cutoff can rewrite history so that the commit list shows
    # post-review code with pre-review dates (#4260). The timeline keeps the SHA a
    # maintainer actually reviewed; prefer the earliest such review's commit.
    timeline = gh(f"repos/fonttools/fonttools/issues/{n}/timeline?per_page=100")[0]
    forced = [e for e in timeline if e.get("event") == "head_ref_force_pushed"
              and (e.get("created_at") or "") > cutoff and (e.get("actor") or {}).get("login") == author]
    reviewed = sorted((e.get("submitted_at") or "", e["commit_id"]) for e in timeline
                      if e.get("event") == "reviewed" and e.get("author_association") in M and e.get("commit_id"))
    if forced and reviewed:
        head = reviewed[0][1]
        git("fetch", "-q", "origin", head)
    elif forced:
        print(json.dumps(dict(pr=int(n), warning="force-pushed after cutoff; head may be post-review")), file=sys.stderr)
    git("fetch", "-q", "origin", f"+pull/{n}/head:refs/pr/{n}")
    # The PR's own base: the parent of its first commit. (rev-list --before on main
    # returns the PR's own commit when the PR was rebase-merged.)
    main = commits[0]["parents"][0]["sha"]
    git("update-ref", f"refs/bt/{n}/head", head)
    git("update-ref", f"refs/bt/{n}/main", main)
    issues = sorted(set(int(x) for x in re.findall(r"(?:#|issues/)(\d{3,5})\b", (pr["title"] or "") + " " + (pr["body"] or "")) if int(x) != int(n)))
    print(json.dumps(dict(pr=int(n), title=pr["title"], head=head, main=main, cutoff=cutoff,
        commits_total=len(commits), commits_before=len(before), issues=issues,
        merged=bool(pr["merged_at"]))))
