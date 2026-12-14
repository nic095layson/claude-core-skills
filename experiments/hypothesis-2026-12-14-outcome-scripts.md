# Hypothesis — Unit 1 of the second gate-fix pull request: the outcome scripts (2026-12-14)

Written before any change to the scripts and before any test of the fix. Scope, method and cost rules:
`results/2026-12-14/second-fix-pr-handoff/HANDOFF.md`. Each later unit pre-registers its own cases before its code.

**Findings in this unit (11).** OS-1 to OS-8, CA-3, CA-5, CB-4, all "LEFT FOR THE SECOND PULL REQUEST" in
`results/2026-11-16/fix-audit/original-findings-status.md` (re-counted 2026-12-14: 128 rows, 61 left, 46 in scope).

**What each reproduction is rebuilt from.** No reproduction script survives
(`results/2026-11-13/merge-audit/recovered-2026-11-16/README.md`). OS-1 has the finder's record and its verifier's
command; OS-2 to OS-8, CA-3 and CA-5 have the verifier's summary line, cut at about 110 characters; CB-4 has no
recovered record, so it is rebuilt from its row in `report/corrections-log.md` (dated 2026-11-12, "20 marker lines
are 13 items"). Where a title is cut, only the part that survives is tested: **CA-3's third clause ("counts a
wee...") and the end of CA-5's title are not recovered and are not tested here.**

**The owner's decisions (card of 2026-12-14).**
- D-U1a, "who caught it": the template gets a sixth column, `Caught by`, holding `owner`, `session` or
  `outside auditor`, read by its header name. New rows go in a new table under the old one; the log stays
  append-only. Old five-column rows keep today's word rule and are reported separately as inferred.
- D-U1b, the unit of a stale rule: one rule is one paragraph (lines between blank lines) that holds a marker; its
  date is the first date in that paragraph. Output names both counts: `N rules (M marker lines)`.

**Method choices stated here (not owner decisions, open to objection).**
- M1. Exit codes. A missing log: exit 0, `[no log file]` (unchanged; P3 of 2026-11-12). A log whose tables have a
  header and no rows (the template): exit 0, 0 rows. A file that exists, is not empty and holds no table the
  reader recognises: exit 2. A stale-rules root where no file is scanned: exit 2.
- M2. A pipe inside a cell is text only when it is inside backticks or escaped (`\|`). A row whose cell count
  then differs from its header's is counted `unparsed`, never guessed.
- M3. A row whose date cell is blank or a hyphen, in a table that has a Date header, is counted `unparsed`.
  A separator row (every cell made of `-`, `:` and spaces) is still skipped.
- M4. In the old five-column table, `owner` in "How it was caught" still means owner-caught and anything else
  session-caught, as today; those rows are also counted under `inferred`. An outside auditor in an old row
  therefore stays in session-caught: that is the old rule, stated, not fixed.
- M5. The marker vocabulary (`UNMEASURED`, `*candidate*`) is not changed. The CB-4 row's "13 items" also left out
  a sentence about a hardening idea that carries `**candidate**`; whether such sentences are rules is a marker
  question, not a unit question. **Stated limit, not fixed in this unit.**
- M6. Implementation by the orchestrator in this session, not by a separate implementer agent: the unit is two
  scripts of 59 and 67 lines. The outside read and the second agent that re-runs every finding stay, as in the
  first fix pull request.

## Cases

Every case is a test in `test_qa_loop.py` (or the mutation runner, U1-9), committed before the fix. Each must
fail on `33b26ea` (the run is recorded in `results/2026-12-14/unit1-outcome-scripts/red-on-main.txt`) and pass
after the fix.

| id | finding | test input | on 33b26ea (red) | after the fix |
|---|---|---|---|---|
| U1-1 | OS-1, CB-4 | one paragraph dated 2026-08-03 with three marker lines; a second paragraph with one | 4 stale | `2 rules (4 marker lines)` |
| U1-2 | OS-2 | a marker five lines below its paragraph's date; a marker whose date is on the line below it | both undated | both dated from the paragraph |
| U1-3 | OS-6 | paragraph `**Appended 2026-10-13** —` whose marker line also names `hypothesis-2026-08-11-x.md` | dated 2026-08-11 | dated 2026-10-13 |
| U1-4 | OS-8 | (a) a non-empty log with no table; (b) a root with no SKILL.md and no instructions | exit 0, clean zero | exit 2, message names the cause |
| U1-5 | OS-4 | rows whose date cell is blank, and `-` | dropped, not counted | `unparsed` 2 |
| U1-6 | OS-5, CA-3 (pipe) | an unbackticked pipe in cell 4; in cell 5; a seventh column after the five | owner moves between columns | pipe rows `unparsed`; the seventh column does not change who caught it |
| U1-7 | CA-3 (cut short) | a dated row with three cells | session-caught | `unparsed` |
| U1-8 | OS-7 | an old table and a new `Caught by` table, one row each of owner, session, outside auditor; an unknown value | no `Caught by`, no `inferred` | split by the column; old rows `inferred`; unknown value `unparsed` |
| U1-9 | OS-3 | `selftest_outcome_mutations.py`: at least 20 one-line breaks of the two scripts, each run against the tests | recorded count of breaks that survive the tests on 33b26ea | 0 survive; control 0 failing |
| U1-10 | CA-5 | the docstring, README row and `weekly_review.sh` heading against what the script does | say "every marker older than 60 days" | describe rules by paragraph; a test checks one paragraph of each kind in U1-1 to U1-3 is listed |

**Repository-level predictions** (from a scratch prototype of D-U1b run on 2026-12-14; a different number is
explained, not adjusted):
- tree at `1ce99d5`, `--today 2026-11-12`: 16 rules older than 60 days from 20 marker lines (the old script: 20);
- tree at `33b26ea`, `--today 2026-12-14`: 20 rules from 22 marker lines (the old script: 22).

**The ten existing tests.** Any that pins a behaviour the owner's decisions changed is rewritten for the new rule;
each rewrite is named in the commit with the reason. None is deleted.

## Done when

1. Every case above red on `33b26ea` (recorded), green after the fix.
2. `bash .claude/skills/diagnostics-and-tooling/scripts/guard_essentials.sh` passes before (recorded) and after.
3. An outside read of the change by a fresh agent, then a second agent re-runs all 11 findings: 11 fixed, or the
   gap named. The orchestrator re-runs U1-1, U1-6 and U1-9 itself.
4. Unit 1's measured cost (agents plus main thread) is recorded and the estimate for Units 2 to 6 re-stated.

## If it breaks

- A case is green on `33b26ea`: the reproduction was rebuilt wrong. Rebuild it from the recovered text again, or
  mark the finding "not reproduced" and say so; never drop the case silently.
- A repository prediction misses: explain the difference by listing the rules that moved.
- The guard fails: check the checker first (adversarial-verify rule 9), then the change.
