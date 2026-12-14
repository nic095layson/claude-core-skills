#!/usr/bin/env python3
"""corrections_rate.py — the outcome metric: wrong statements made to the owner, per ISO week, and who caught them.

Why it exists (audit of 2026-11-12): every gate in the library checks process — did a governor load, was a
plan shown. None counted how often the owner was told something false. One project kept a corrections log
(7 rows in two days, 2 caught through the owner); this script turns any project's log into a rate, so a
change to the rules can be judged by whether the rate falls.

Input: a markdown file holding one or more tables. A table counts when its header row has a `Date` column;
every cell is read by its header name, never by its position (2026-12-14, findings OS-5, CA-3).

Who caught a row (owner decision of 2026-12-14, finding OS-7):
- a table with a `Caught by` column: that cell must be `owner`, `session` or `outside auditor`;
- an older table without it: the row is owner-caught when its `How it was caught` cell names the owner, and
  session-caught otherwise. Those rows are also counted as `inferred`, because the split is a word match, not a
  recorded field; an outside auditor in such a row lands in session-caught.

A row is counted as `unparsed`, never dropped and never guessed, when: its date cell is not a date (blank and
`-` included); its cell count differs from its header's (a stray pipe, or a row cut short); or its `Caught by`
value is not one of the three. A pipe inside backticks, or escaped as `\\|`, is text, not a cell border.

Exit status: 0 with zero rows when the log is missing (`[no log file]`), or holds only headings and tables
with no rows (the template). 2 when the file has other content but no table with a `Date` column: an
unreadable log is not a clean zero (finding OS-8).

Usage: corrections_rate.py LOG.md [--json]
"""
import datetime
import json
import os
import re
import sys

OWNER = re.compile(r"\bowner\b", re.I)
CAUGHT_BY = {"owner": "owner_caught", "session": "session_caught", "outside auditor": "auditor_caught"}
SEPARATOR = re.compile(r"^[\s:\-]+$")


def cells_of(line):
    """Split one table line into cells; a pipe inside backticks or after a backslash is text."""
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    out, cur, tick, i = [], [], False, 0
    while i < len(s):
        ch = s[i]
        if ch == "\\" and i + 1 < len(s) and s[i + 1] == "|":
            cur.append("|"); i += 2; continue
        if ch == "`":
            tick = not tick
        if ch == "|" and not tick:
            out.append("".join(cur).strip()); cur = []
        else:
            cur.append(ch)
        i += 1
    out.append("".join(cur).strip())
    return out


def parse(path):
    """Return (rows, unparsed, exists, readable). rows: list of (date, who, inferred)."""
    rows, unparsed = [], 0
    if not os.path.exists(path):
        return rows, unparsed, False, True
    lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
    header, tables, other = None, 0, False
    for line in lines:
        if not line.lstrip().startswith("|"):
            header = None
            if line.strip() and not line.lstrip().startswith("#"):
                other = True
            continue
        cells = cells_of(line)
        if header is None:
            names = [c.lower() for c in cells]
            if "date" in names:
                header = names; tables += 1
            else:
                header = []          # a table without a Date column: its rows are not read
                other = True
            continue
        if not header or all(SEPARATOR.match(c) for c in cells if c) and any(cells):
            continue
        if len(cells) != len(header):
            unparsed += 1; continue
        row = dict(zip(header, cells))
        try:
            d = datetime.date.fromisoformat(row["date"])
        except ValueError:
            unparsed += 1; continue
        if "caught by" in row:
            who = CAUGHT_BY.get(row["caught by"].strip().lower())
            if who is None:
                unparsed += 1; continue
            rows.append((d, who, False))
        elif "how it was caught" in row:
            rows.append((d, "owner_caught" if OWNER.search(row["how it was caught"]) else "session_caught", True))
        else:
            unparsed += 1
    readable = tables > 0 or not other
    return rows, unparsed, True, readable


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__); sys.exit(2)
    rows, unparsed, exists, readable = parse(args[0])
    if not readable:
        msg = f"CORRECTIONS: {args[0]}: no table with a Date column; the log cannot be read (not a clean zero)"
        print(msg); print(msg, file=sys.stderr); sys.exit(2)
    weeks = {}
    for d, who, inferred in rows:
        y, w, _ = d.isocalendar()
        k = f"{y}-W{w:02d}"
        e = weeks.setdefault(k, {"total": 0, "owner_caught": 0, "session_caught": 0, "auditor_caught": 0, "inferred": 0})
        e["total"] += 1
        e[who] += 1
        e["inferred"] += inferred
    out = {"log": args[0], "exists": exists, "rows": len(rows), "unparsed": unparsed, "weeks": dict(sorted(weeks.items()))}
    if "--json" in sys.argv:
        print(json.dumps(out, indent=1)); return
    per = "; ".join(f"{k}: {v['total']} (owner caught {v['owner_caught']}) [outside auditor {v['auditor_caught']}; "
                    f"{v['inferred']} inferred]" for k, v in out["weeks"].items()) or "none"
    note = "" if exists else " [no log file]"
    print(f"CORRECTIONS: {len(rows)} rows, {unparsed} unparsed{note} — {per}")


if __name__ == "__main__":
    main()
