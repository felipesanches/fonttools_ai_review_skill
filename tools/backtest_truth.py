#!/usr/bin/env python3
"""Collect the ground truth for a backtested PR: everything maintainers said and did after
the contributor submitted it.

Question it answers: what did the maintainers actually ask for, fix or decide, so a blind
review's findings can be scored against it?

Usage: backtest_truth.py <fonttools-clone> <PR> ... > truth.md   (needs authenticated gh)
Per PR: outcome, maintainer comments/reviews/inline comments (with path:line), and the
commits on the PR branch not authored by the PR author (maintainer follow-ups), with stats.
"""
import json, subprocess, sys
M = {"MEMBER", "OWNER", "COLLABORATOR"}
clone, prs = sys.argv[1], sys.argv[2:]
def gh(path):
    out = subprocess.check_output(["gh", "api", "--paginate", "--jq", ".[]", path], text=True)
    return [json.loads(l) for l in out.splitlines() if l.strip()]
for n in prs:
    pr = json.loads(subprocess.check_output(["gh", "api", f"repos/fonttools/fonttools/pulls/{n}"]))
    author = pr["user"]["login"]
    print(f"\n## #{n} {pr['title']}\n")
    print(f"outcome: {'merged' if pr['merged_at'] else pr['state']}; author @{author}\n")
    items = []
    for c in gh(f"repos/fonttools/fonttools/issues/{n}/comments?per_page=100"):
        if c["author_association"] in M:
            items.append((c["created_at"], c["user"]["login"], "comment", "", c["body"]))
    for c in gh(f"repos/fonttools/fonttools/pulls/{n}/comments?per_page=100"):
        if c["author_association"] in M:
            items.append((c["created_at"], c["user"]["login"], "inline",
                          f"{c['path']}:{c.get('line') or c.get('original_line')}", c["body"]))
    for r in gh(f"repos/fonttools/fonttools/pulls/{n}/reviews?per_page=100"):
        if r["author_association"] in M and (r["body"] or r["state"] != "COMMENTED"):
            items.append((r.get("submitted_at") or "", r["user"]["login"], f"review {r['state']}", "", r["body"] or ""))
    for t, u, kind, where, body in sorted(items):
        print(f"- {t[:16]} @{u} {kind} {where}\n  " + body.strip().replace("\n", "\n  ") + "\n")
    commits = gh(f"repos/fonttools/fonttools/pulls/{n}/commits?per_page=100")
    follow = [c for c in commits if (c.get("author") or {}).get("login") != author]
    if follow:
        print("maintainer follow-up commits on the branch:\n")
        for c in follow:
            stat = subprocess.run(["git", "-C", clone, "show", "--stat", "--format=", c["sha"]],
                                  capture_output=True, text=True).stdout.strip().splitlines()
            print(f"- {c['sha'][:9]} @{(c.get('author') or {}).get('login')}: "
                  + c["commit"]["message"].strip().replace("\n", "\n  "))
            if stat: print("  " + stat[-1].strip())
            print()
