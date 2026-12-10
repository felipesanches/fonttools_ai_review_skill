#!/usr/bin/env python3
"""Make a copy of the skill with every sentence that cites a given PR removed.

Question it answers: does the skill find a maintainer's point without being told it? The
rule files use resolved PRs as examples, so a backtest on such a PR must not see them.
Removes, in every .md of the skill: list items and sentences containing '#N', and the
number from 'Source:' lines. Prints how many sentences went.

Usage: redact_skill.py <skill-dir> <out-dir> <N> [<N> ...]
"""
import os, re, shutil, sys
src, out, nums = sys.argv[1], sys.argv[2], sys.argv[3:]
assert os.path.abspath(out) != os.path.abspath(src)
assert all(n.isdigit() for n in nums), nums
if os.path.isdir(out):
    # only ever replace an earlier copy of the skill
    assert os.path.isfile(os.path.join(out, "SKILL.md")), f"{out} exists and is not a skill copy"
    shutil.rmtree(out)
shutil.copytree(src, out)
pat = re.compile(r"#(?:%s)\b" % "|".join(nums))
removed = 0
SENT = re.compile(r"(?<=[.!?)\"])\s+(?=[A-Z(`\"*])")
for name in os.listdir(out):
    if not name.endswith(".md"):
        continue
    path = os.path.join(out, name)
    lines = []
    for line in open(path):
        if not pat.search(line):
            lines.append(line); continue
        if re.match(r"\s*- Source:", line):
            line = pat.sub("", line)
            line = re.sub(r",\s*,", ",", line); line = re.sub(r":\s*,", ":", line)
            line = re.sub(r",\s*$", "", line.rstrip()) + "\n"
            lines.append(line); continue
        if re.match(r"\s*([-*]|\d+\.)\s", line) and not line.lstrip().startswith("- Grep"):
            removed += 1; continue          # a list item citing the PR: drop it whole
        parts = SENT.split(line.rstrip("\n"))
        keep = [p for p in parts if not pat.search(p)]
        removed += len(parts) - len(keep)
        lines.append(" ".join(keep) + "\n")
    open(path, "w").writelines(lines)
left = [f for f in os.listdir(out) if f.endswith(".md") and pat.search(open(os.path.join(out, f)).read())]
print(f"removed {removed} sentences/items citing {nums}; still citing: {left}")
