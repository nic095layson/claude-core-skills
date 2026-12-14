#!/usr/bin/env python3
"""stale_rules.py — the pruning list: rules still marked UNMEASURED or candidate long after they were written.

Why it exists (audit of 2026-11-12): the instructions block grew from 5,295 to 9,096 characters and most
additions were marked UNMEASURED; nothing has been retired on evidence since 2026-07. A rule nobody measured
is a cost with an unknown benefit. It reports; it changes nothing.

What it counts (owner decision of 2026-12-14, findings OS-1, OS-2, OS-6, CB-4, CA-5): one rule is one paragraph
(the lines between two blank lines) that holds at least one marker line, `UNMEASURED` or `*candidate*`. The
rule's date is the first date written anywhere in that paragraph, such as the date of an "Appended" heading. A
paragraph with no date is counted as undated. Rules are listed oldest first, each with its number of marker
lines, and the header gives both counts: `N rules (M marker lines)`. A bulleted list with no blank lines between
its items is one paragraph, so it counts as one rule.

Exit status 2 when no file is scanned under the root: an empty scan is not a clean zero (finding OS-8).

Usage: stale_rules.py [--root DIR] [--days 60] [--today YYYY-MM-DD] [--json]
Scans: .claude/skills/*/SKILL.md and instructions/*.md under the root.
"""
import argparse
import datetime
import glob
import json
import os
import re
import sys

MARK = re.compile(r"UNMEASURED|\*candidate\*")
DATE = re.compile(r"\b(20\d\d-\d\d-\d\d)\b")


def paragraphs(lines):
    """Yield lists of (index, line) for each run of non-blank lines."""
    cur = []
    for i, line in enumerate(lines):
        if line.strip():
            cur.append((i, line))
        elif cur:
            yield cur; cur = []
    if cur:
        yield cur


def first_date(block):
    for _, line in block:
        for x in DATE.findall(line):
            try:
                return datetime.date.fromisoformat(x)
            except ValueError:
                continue
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="."); ap.add_argument("--days", type=int, default=60)
    ap.add_argument("--today"); ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    today = datetime.date.fromisoformat(a.today) if a.today else datetime.date.today()
    files = sorted(glob.glob(os.path.join(a.root, ".claude", "skills", "*", "SKILL.md")) +
                   glob.glob(os.path.join(a.root, "instructions", "*.md")))
    if not files:
        msg = f"STALE RULES: no files scanned under {a.root} (looked for .claude/skills/*/SKILL.md and instructions/*.md)"
        print(msg); print(msg, file=sys.stderr); sys.exit(2)
    stale, fresh, undated = [], 0, 0
    for f in files:
        lines = open(f, encoding="utf-8", errors="replace").read().splitlines()
        for block in paragraphs(lines):
            marks = [(i, line) for i, line in block if MARK.search(line)]
            if not marks:
                continue
            d = first_date(block)
            if d is None:
                undated += 1; continue
            age = (today - d).days
            if age > a.days:
                stale.append({"file": os.path.relpath(f, a.root), "line": marks[0][0] + 1, "date": str(d),
                              "age_days": age, "marker_lines": len(marks), "text": marks[0][1].strip()[:110]})
            else:
                fresh += 1
    stale.sort(key=lambda x: -x["age_days"])
    lines_n = sum(s["marker_lines"] for s in stale)
    if a.json:
        print(json.dumps({"today": str(today), "days": a.days, "stale": stale, "marker_lines": lines_n,
                          "fresh": fresh, "undated": undated}, indent=1)); return
    print(f"STALE RULES: {len(stale)} rules ({lines_n} marker lines) older than {a.days} days, "
          f"{fresh} newer, {undated} undated (as of {today})")
    for s in stale:
        print(f"  {s['age_days']:>4}d  {s['file']}:{s['line']}  ({s['marker_lines']} lines)  {s['text']}")


if __name__ == "__main__":
    main()
