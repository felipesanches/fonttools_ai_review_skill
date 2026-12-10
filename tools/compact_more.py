#!/usr/bin/env python3
"""Compact the output of tools/fetch_more.sh into the corpus directory.

Writes review_summaries.jsonl (non-empty review bodies by maintainers on outside PRs)
and older_issue_comments.jsonl (maintainer comments from issues/comments pages 9+).
Usage: compact_more.py <fetch_more-out-dir> <corpus-dir>
"""
import glob, json, os, re, sys
src, out = sys.argv[1], sys.argv[2]
M = {"MEMBER", "OWNER", "COLLABORATOR"}
pulls = {json.loads(l)["number"]: json.loads(l) for l in open(os.path.join(out, "pulls.jsonl"))}
n = 0
with open(os.path.join(out, "review_summaries.jsonl"), "w") as f:
    for path in sorted(glob.glob(os.path.join(src, "reviews", "*.json"))):
        num = int(os.path.basename(path)[:-5])
        for r in json.load(open(path)):
            if r["author_association"] in M and (r["body"] or "").strip():
                p = pulls.get(num, {})
                f.write(json.dumps(dict(pr=num, user=r["user"]["login"], state=r["state"],
                    created=(r.get("submitted_at") or "")[:10], body=r["body"],
                    pr_author=p.get("user"), merged=p.get("merged"))) + "\n"); n += 1
m = 0
with open(os.path.join(out, "older_issue_comments.jsonl"), "w") as f:
    for path in sorted(glob.glob(os.path.join(src, "ic_*.json")), key=lambda s: int(re.findall(r"\d+", os.path.basename(s))[0])):
        for c in json.load(open(path)):
            if c["author_association"] in M:
                num = int(c["issue_url"].rsplit("/", 1)[1])
                f.write(json.dumps(dict(num=num, user=c["user"]["login"], created=c["created_at"][:10],
                    body=c["body"])) + "\n"); m += 1
print(f"{n} maintainer review summaries, {m} older maintainer comments")
