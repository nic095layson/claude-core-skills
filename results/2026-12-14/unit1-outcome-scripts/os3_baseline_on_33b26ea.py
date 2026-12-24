#!/usr/bin/env python3
"""OS-3 red evidence: one-line breaks of the scripts AS THEY WERE at 33b26ea, run against the tests of 33b26ea.

The audit's own 20 breaks were not recovered (results/2026-11-13/merge-audit/recovered-2026-11-16/README.md), so
these are rebuilt: one break per line of the old scripts that computes a counted value. Usage:
    python3 os3_baseline_on_33b26ea.py   (needs git; exports 33b26ea to a scratch directory)
"""
import os, shutil, subprocess, sys, tempfile
REPO = subprocess.check_output(["git", "rev-parse", "--show-toplevel"], text=True).strip()
REL = ".claude/skills/independent-audit/scripts"
CR, SR = "corrections_rate.py", "stale_rules.py"
BREAKS = [
    ("B01", CR, 'OWNER = re.compile(r"\\bowner\\b", re.I)', 'OWNER = re.compile(r"\\bnobody\\b", re.I)'),
    ("B02", CR, "unparsed += 1\n            continue", "continue"),
    ("B03", CR, 'k = f"{y}-W{w:02d}"', 'k = f"{y}-W{w + 1:02d}"'),
    ("B04", CR, 'e["total"] += 1', 'e["total"] += 0'),
    ("B05", CR, "cells[-2] if len(cells) >= 5", "cells[3] if len(cells) >= 5"),
    ("B06", CR, 'e["owner_caught" if owner else "session_caught"] += 1', 'e["session_caught"] += 1'),
    ("B07", CR, '"rows": len(rows),', '"rows": len(rows) + unparsed,'),
    ("B08", SR, 'MARK = re.compile(r"UNMEASURED|\\*candidate\\*")', 'MARK = re.compile(r"UNMEASURED")'),
    ("B09", SR, "lines[max(0, i - 3):i][::-1]", "lines[max(0, i - 1):i][::-1]"),
    ("B10", SR, "if age > a.days:", "if age >= a.days:"),
    ("B11", SR, "undated += 1; continue\n            try:", "continue\n            try:"),
    ("B12", SR, "stale.sort(key=lambda x: -x[\"age_days\"])", "stale.sort(key=lambda x: x[\"age_days\"])"),
    ("B13", SR, '"line": i + 1', '"line": i'),
    ("B14", SR, 'glob.glob(os.path.join(a.root, "instructions", "*.md"))', "[]"),
    ("B15", SR, "                fresh += 1", "                pass"),
]
def tests(d):
    r = subprocess.run([sys.executable, "-W", "ignore", os.path.join(d, REL, "test_qa_loop.py")], capture_output=True, text=True)
    return {l.split(" ")[1] for l in r.stderr.splitlines() if l.startswith(("FAIL: ", "ERROR: "))}
t = tempfile.mkdtemp()
try:
    subprocess.run(f"git -C {REPO} archive 33b26ea | tar -x -C {t}", shell=True, check=True)
    control = tests(t); caught = survived = stale = 0
    for bid, f, old, new in BREAKS:
        p = os.path.join(t, REL, f); src = open(p).read()
        if src.count(old) != 1:
            print(f"{bid} | {f} | STALE"); stale += 1; continue
        open(p, "w").write(src.replace(old, new)); fail = tests(t) - control; open(p, "w").write(src)
        print(f"{bid} | {f} | " + (f"caught by {sorted(fail)[0]}" if fail else "SURVIVED") + f" | {old!r} -> {new!r}")
        caught += bool(fail); survived += not fail
    print(f"== 33b26ea: {len(BREAKS)} breaks: {caught} caught, {survived} survived, {stale} stale; control: {len(control)} failing ==")
finally:
    shutil.rmtree(t, ignore_errors=True)
