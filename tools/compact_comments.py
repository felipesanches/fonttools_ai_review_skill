#!/usr/bin/env python3
"""Compact GitHub API dumps of fonttools review comments into JSONL for rule mining.

Question it answers: what do fonttools maintainers say when reviewing other people's PRs?

Usage: compact_comments.py <api-dump-dir> <out-dir>
  <api-dump-dir> holds prc_*.json (GET /repos/fonttools/fonttools/pulls/comments),
  ic_*.json (GET .../issues/comments) and pulls_*.json (GET .../pulls?state=all),
  fetched with per_page=100, sort=created, direction=desc (see fetch_api.sh).
Writes <out-dir>/pulls.jsonl, review_comments.jsonl, issue_comments.jsonl;
comment lines keep only maintainer comments (author_association MEMBER/OWNER/COLLABORATOR)
on PRs that a maintainer did not open.
"""
import glob, json, os, re, sys

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
MAINT = {"MEMBER", "OWNER", "COLLABORATOR"}

def load(pat):
    items = []
    for f in sorted(glob.glob(os.path.join(src, pat))):
        items += json.load(open(f))
    return items

pulls = {}
for p in load("pulls_*.json"):
    pulls[p["number"]] = dict(
        number=p["number"], title=p["title"], user=p["user"]["login"],
        assoc=p["author_association"], created=p["created_at"][:10],
        merged=bool(p["merged_at"]), state=p["state"],
        body=(p["body"] or "")[:3000],
    )
with open(os.path.join(out, "pulls.jsonl"), "w") as f:
    for p in sorted(pulls.values(), key=lambda p: -p["number"]):
        f.write(json.dumps(p) + "\n")

def prnum(url):
    m = re.search(r"/(?:pulls|issues)/(\d+)$", url)
    return int(m.group(1)) if m else None

n = 0
with open(os.path.join(out, "review_comments.jsonl"), "w") as f:
    for c in load("prc_*.json"):
        if c["author_association"] not in MAINT:
            continue
        num = prnum(c["pull_request_url"])
        p = pulls.get(num)
        if p and p["assoc"] in MAINT:
            continue
        f.write(json.dumps(dict(
            pr=num, user=c["user"]["login"], created=c["created_at"][:10],
            path=c["path"], line=c.get("line") or c.get("original_line"),
            hunk="\n".join(c["diff_hunk"].splitlines()[-8:]), body=c["body"],
            pr_author=p and p["user"], merged=p and p["merged"],
        )) + "\n")
        n += 1
m = 0
with open(os.path.join(out, "issue_comments.jsonl"), "w") as f:
    for c in load("ic_*.json"):
        if c["author_association"] not in MAINT:
            continue
        num = prnum(c["issue_url"])
        p = pulls.get(num)
        f.write(json.dumps(dict(
            num=num, is_pr=p is not None, user=c["user"]["login"],
            created=c["created_at"][:10], body=c["body"],
            pr_author=p and p["user"], pr_assoc=p and p["assoc"], merged=p and p["merged"],
        )) + "\n")
        m += 1
print(f"{len(pulls)} pulls, {n} maintainer review comments, {m} maintainer issue/PR comments")
