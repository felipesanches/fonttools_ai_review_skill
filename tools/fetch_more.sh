#!/bin/sh
# Extend the corpus with data that needs an authenticated gh (5000 requests/hour):
#  - review summaries (the text submitted with Approve / Request changes / Comment)
#    for every outside PR in <corpus-dir>/pulls.jsonl;
#  - older issue/PR conversation comments (pages 9..LAST of issues/comments, newest first).
# Question it answers: what do maintainers say in review summaries and before 2025-08?
# Usage: tools/fetch_more.sh <corpus-dir> <out-dir> [last-page=40]   (about 300 + 32 requests)
# Then:  tools/compact_more.py <out-dir> <corpus-dir>
set -eu
corpus=${1:?usage: fetch_more.sh <corpus-dir> <out-dir> [last-page]}
out=${2:?usage: fetch_more.sh <corpus-dir> <out-dir> [last-page]}; last=${3:-40}
mkdir -p "$out/reviews"
python3 -c '
import json,sys
for l in open(sys.argv[1] + "/pulls.jsonl"):
    p=json.loads(l)
    if p["assoc"] not in ("MEMBER","OWNER","COLLABORATOR"): print(p["number"])
' "$corpus" | while read -r n; do
  [ -s "$out/reviews/$n.json" ] || gh api "repos/fonttools/fonttools/pulls/$n/reviews?per_page=100" > "$out/reviews/$n.json"
done
p=9; while [ $p -le "$last" ]; do
  [ -s "$out/ic_$p.json" ] || gh api "repos/fonttools/fonttools/issues/comments?sort=created&direction=desc&per_page=100&page=$p" > "$out/ic_$p.json"
  p=$((p+1)); done
