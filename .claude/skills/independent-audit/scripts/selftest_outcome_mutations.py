#!/usr/bin/env python3
"""Deliberate breaks of the two outcome scripts, and their runner (finding OS-3, Unit 1 of the second gate-fix PR).

A test file that passes proves little by itself: it also has to fail when the code is wrong. On 2026-11-14 the
audit found test_qa_loop.py green under 20 of 20 changes to what corrections_rate.py and stale_rules.py compute.
Each break below is ONE text replacement in one script. The runner copies the repository (without .git) into a
scratch tree, applies one break, and runs test_qa_loop.py on the copy. A case that already fails in the control
run (no break) catches nothing.

    python3 selftest_outcome_mutations.py [--list] [id ...]

    id | file | caught / SURVIVED / STALE | the rule the break removes
    == N breaks: C caught, S survived, T stale; control: F failing ==

STALE means the text to replace is not found exactly once: the code moved and the break must follow it. When a
rule changes on purpose, rewrite the break for the new rule, never the other way round. Exit 0 only when the
control is clean and every break is caught. Standard library only.
"""
import glob
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
CR, SR = "corrections_rate.py", "stale_rules.py"

BREAKS = [
    # corrections_rate.py
    ("C01", CR, r'OWNER = re.compile(r"\bowner\b", re.I)', r'OWNER = re.compile(r"\bnobody\b", re.I)', "old rows: 'owner' in How it was caught means owner-caught"),
    ("C02", CR, '"owner": "owner_caught"', '"owner": "session_caught"', "Caught by = owner counts as owner-caught"),
    ("C03", CR, '"outside auditor": "auditor_caught"', '"outside auditor": "session_caught"', "Caught by = outside auditor counts as auditor-caught"),
    ("C04", CR, "tick = not tick", "tick = tick", "a pipe inside backticks is text"),
    ("C05", CR, 'if ch == "\\\\" and i + 1 < len(s) and s[i + 1] == "|":', "if False:", "an escaped pipe is text"),
    ("C06", CR, "if len(cells) != len(header):", "if False:", "a row whose cell count differs from its header's is unparsed"),
    ("C07", CR, "d = datetime.date.fromisoformat(row[\"date\"])\n        except ValueError:\n            unparsed += 1; continue",
     "d = datetime.date.fromisoformat(row[\"date\"])\n        except ValueError:\n            continue", "a row whose date cell is not a date is counted unparsed"),
    ("C08", CR, "if who is None:\n                unparsed += 1; continue", "if who is None:\n                who = \"session_caught\"", "an unknown Caught by value is unparsed, not guessed"),
    ("C09", CR, 'else "session_caught", True))', 'else "session_caught", False))', "old-table rows are counted as inferred"),
    ("C10", CR, 'if "date" in names:', 'if "when" in names:', "a table counts when its header has a Date column"),
    ("C11", CR, "readable = tables > 0 or not other", "readable = True", "a log with content and no Date table is unreadable"),
    ("C12", CR, 'if line.strip() and not line.lstrip().startswith("#"):', "if line.strip():", "headings alone do not make a log unreadable"),
    ("C13", CR, "print(msg); print(msg, file=sys.stderr); sys.exit(2)\n    weeks", "print(msg); print(msg, file=sys.stderr); sys.exit(0)\n    weeks", "an unreadable log exits 2"),
    ("C14", CR, 'k = f"{y}-W{w:02d}"', 'k = f"{y}-W{w + 1:02d}"', "rows are grouped by ISO week"),
    ("C15", CR, 'e["total"] += 1', 'e["total"] += 0', "every parsed row is in its week's total"),
    ("C16", CR, "if not header or all(SEPARATOR.match(c) for c in cells if c) and any(cells):", "if not header:", "the separator row is not a data row"),
    ("C17", CR, "            header = None\n", "            pass\n", "a non-table line ends the table; the next table has its own header"),
    ("C18", CR, '"rows": len(rows),', '"rows": len(rows) + unparsed,', "unparsed rows are not counted as rows"),
    ("C19", CR, 'elif "how it was caught" in row:', 'elif "how it was caught" in row and False:', "an old-table row is classified by How it was caught"),
    ("C20", CR, 'e["inferred"] += inferred', 'e["inferred"] += 0', "inferred rows are counted per week"),
    # stale_rules.py
    ("S01", SR, r'MARK = re.compile(r"UNMEASURED|\*candidate\*")', r'MARK = re.compile(r"UNMEASURED")', "*candidate* is a marker"),
    ("S02", SR, r'MARK = re.compile(r"UNMEASURED|\*candidate\*")', r'MARK = re.compile(r"\*candidate\*")', "UNMEASURED is a marker"),
    ("S03", SR, "        if line.strip():\n            cur.append((i, line))", "        if True:\n            cur.append((i, line))", "a blank line ends a paragraph"),
    ("S04", SR, "    for _, line in block:\n        for x in DATE.findall(line):", "    for _, line in block[::-1]:\n        for x in DATE.findall(line):", "a rule is dated by the first date of its paragraph"),
    ("S05", SR, "if age > a.days:", "if age >= a.days:", "a rule exactly --days old is not stale"),
    ("S06", SR, "undated += 1; continue", "continue", "an undated rule is counted"),
    ("S07", SR, "                fresh += 1", "                pass", "a fresh rule is counted"),
    ("S08", SR, 'stale.sort(key=lambda x: -x["age_days"])', 'stale.sort(key=lambda x: x["age_days"])', "oldest first"),
    ("S09", SR, '"marker_lines": len(marks)', '"marker_lines": 1', "each rule carries its number of marker lines"),
    ("S10", SR, "print(msg); print(msg, file=sys.stderr); sys.exit(2)", "print(msg); print(msg, file=sys.stderr); sys.exit(0)", "an empty scan exits 2"),
    ("S11", SR, '"line": marks[0][0] + 1', '"line": marks[0][0]', "a rule names its first marker line, counted from 1"),
    ("S12", SR, "            if not marks:\n                continue", "            if False:\n                continue", "a paragraph without a marker is not a rule"),
    ("S13", SR, "    if cur:\n        yield cur\n", "", "the last paragraph of a file is read"),
    ("S14", SR, 'glob.glob(os.path.join(a.root, "instructions", "*.md"))', "[]", "instructions/*.md is scanned"),
    ("S15", SR, 'glob.glob(os.path.join(a.root, ".claude", "skills", "*", "SKILL.md"))', "[]", "every SKILL.md is scanned"),
    ("S16", SR, "lines_n = sum(s[\"marker_lines\"] for s in stale)", "lines_n = len(stale)", "the header counts marker lines, not rules"),
]


def scratch_tree():
    """A copy of the repository (without .git), so the tests that read the whole library run as they do in place."""
    t = tempfile.mkdtemp(prefix="outcome-mut-")
    shutil.copytree(REPO, t, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".git", "__pycache__"))
    return t, os.path.join(t, os.path.relpath(HERE, REPO))


def run_tests(scripts):
    r = subprocess.run([sys.executable, "-W", "ignore", os.path.join(scripts, "test_qa_loop.py")],
                       capture_output=True, text=True, cwd=scripts)
    failing = [l.split(" ")[1] for l in r.stderr.splitlines() if l.startswith(("FAIL: ", "ERROR: "))]
    return r.returncode, failing


def main():
    want = [a for a in sys.argv[1:] if not a.startswith("--")]
    breaks = [b for b in BREAKS if not want or any(b[0].startswith(w) for w in want)]
    if "--list" in sys.argv:
        for b in breaks:
            print(f"{b[0]} | {b[1]} | {b[4]}")
        return 0
    t, scripts = scratch_tree()
    try:
        rc, failing = run_tests(scripts)
        caught = survived = stale = 0
        for bid, f, old, new, rule in breaks:
            p = os.path.join(scripts, f)
            src = open(p, encoding="utf-8").read()
            if src.count(old) != 1:
                print(f"{bid} | {f} | STALE | {rule}"); stale += 1; continue
            open(p, "w", encoding="utf-8").write(src.replace(old, new))
            brc, bfail = run_tests(scripts)
            open(p, "w", encoding="utf-8").write(src)
            new_fail = [x for x in bfail if x not in failing]   # a case already failing in the control catches nothing
            if new_fail:
                print(f"{bid} | {f} | caught by {new_fail[0]} | {rule}"); caught += 1
            else:
                print(f"{bid} | {f} | SURVIVED | {rule}"); survived += 1
        print(f"== {len(breaks)} breaks: {caught} caught, {survived} survived, {stale} stale; control: {len(failing)} failing ==")
        return 0 if rc == 0 and not failing and survived == 0 and stale == 0 else 1
    finally:
        shutil.rmtree(t, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
