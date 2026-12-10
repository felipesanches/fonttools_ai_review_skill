#!/usr/bin/env python3
"""Write the blind input for a backtested PR: its title and description as they were at
the cutoff (before maintainer feedback), with no outcome fields.

Question it answers: what did the contributor actually submit, before review edits?
The description comes from GraphQL userContentEdits (the newest edit at or before the
cutoff; the oldest edit is the original). The title is rewound through the timeline's
'renamed' events.

Usage: backtest_input.py <inputs.jsonl> <out-dir> [PR ...]   (needs authenticated gh)
Writes <out-dir>/<N>.input.md for each PR in inputs.jsonl (or only those listed).
"""
import json, os, subprocess, sys
inputs, out = sys.argv[1], sys.argv[2]
only = {int(x) for x in sys.argv[3:]}
os.makedirs(out, exist_ok=True)
def gh_json(args):
    return json.loads(subprocess.check_output(["gh", "api", *args]))
Q = """query($n:Int!){repository(owner:"fonttools",name:"fonttools"){pullRequest(number:$n){
 title body createdAt userContentEdits(first:100){nodes{editedAt diff}}}}}"""
for line in open(inputs):
    d = json.loads(line)
    n, cutoff = d["pr"], d["cutoff"]
    if only and n not in only:
        continue
    pr = gh_json(["graphql", "-f", f"query={Q}", "-F", f"n={n}"])["data"]["repository"]["pullRequest"]
    edits = sorted((e["editedAt"], e["diff"] or "") for e in pr["userContentEdits"]["nodes"])
    at = [e for e in edits if e[0] <= cutoff]
    body = at[-1][1] if at else (pr["body"] if not edits else edits[0][1])
    title = pr["title"]
    out_lines = subprocess.check_output(["gh", "api", "--paginate", "--jq",
        '.[] | select(.event=="renamed") | [.created_at, .rename.from, .rename.to] | @json',
        f"repos/fonttools/fonttools/issues/{n}/timeline?per_page=100"], text=True)
    for ev in reversed([json.loads(l) for l in out_lines.splitlines() if l.strip()]):
        if ev[0] > cutoff and ev[2] == title:
            title = ev[1]
    with open(os.path.join(out, f"{n}.input.md"), "w") as f:
        f.write(f"# PR #{n} as submitted (blind input)\n\n- opened: {pr['createdAt']}\n"
                f"- review as of: {cutoff}\n- referenced numbers: {d['issues']}\n\n"
                f"## Title\n\n{title}\n\n## Description\n\n{body.strip()}\n")
    print(n, len(body), "chars;", "edited before cutoff" if len(at) > 1 else "original")
