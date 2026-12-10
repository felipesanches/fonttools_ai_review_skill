#!/bin/sh
# Download the raw GitHub API data that the fonttools-review rules were mined from.
#
# Question it answers: what have fonttools maintainers said in review, and what does the
# incoming PR stream look like?
#
# Usage: tools/fetch_api.sh <out-dir> [pages]
#   Unauthenticated: 2*pages + 5 requests (default pages=8 -> 21 of the 60/hour limit).
#   Set GH_TOKEN to raise the limit. Output: prc_N.json (PR review comments),
#   ic_N.json (issue + PR conversation comments), pulls_N.json (last 500 PRs, all states).
# Then: tools/compact_comments.py <out-dir> <corpus-dir>
set -eu
out=${1:?usage: fetch_api.sh <out-dir> [pages]}
pages=${2:-8}
mkdir -p "$out"
api=https://api.github.com/repos/fonttools/fonttools
auth=""
[ -n "${GH_TOKEN:-}" ] && auth="Authorization: Bearer $GH_TOKEN"
get() { curl -sf ${auth:+-H "$auth"} "$1" -o "$2"; }
p=1; while [ $p -le "$pages" ]; do
  get "$api/pulls/comments?sort=created&direction=desc&per_page=100&page=$p" "$out/prc_$p.json"
  get "$api/issues/comments?sort=created&direction=desc&per_page=100&page=$p" "$out/ic_$p.json"
  p=$((p+1)); done
for p in 1 2 3 4 5; do
  get "$api/pulls?state=all&sort=created&direction=desc&per_page=100&page=$p" "$out/pulls_$p.json"
done
