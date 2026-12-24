# Unit 1 of the second gate-fix pull request: the outcome scripts (2026-12-14)

**11 findings (OS-1 to OS-8, CA-3, CA-5, CB-4) have red-first tests that now pass. The outside read and the
second agent's re-run of all 11 have NOT run yet, so none of the 11 is "fixed and re-run by an outside auditor".**

Pre-registration: `experiments/hypothesis-2026-12-14-outcome-scripts.md` (committed before the fix, `c87062f`).

## Records in this folder

| file | what it is |
|---|---|
| `red-on-main.txt` | the new tests run against the scripts of `33b26ea`: 13 finding cases fail, 2 controls pass |
| `green-after.txt` | all 26 tests on the fixed scripts: pass |
| `mutations-after.txt` | `selftest_outcome_mutations.py`: 36 breaks, 36 caught, 0 survived, control 0 failing |
| `os3_baseline_on_33b26ea.py`, `os3-baseline-on-33b26ea.txt` | OS-3 red evidence: 15 rebuilt breaks of the old scripts against the old tests; 6 survive |
| `repo-predictions.txt` | old and new `stale_rules.py` on two trees |
| `guard-before.txt`, `guard-after.txt` | the guard: PASS before (only its last 6 lines were kept), PASS after (45 checks) |

## Against the pre-registration

| Pre-registered | Result |
|---|---|
| U1-1 to U1-8, U1-10: red on `33b26ea`, green after | all red (`red-on-main.txt`), all green (`green-after.txt`) |
| U1-9: breaks survive on `33b26ea`; 0 survive after | 6 of 15 survive on `33b26ea`; 0 of 36 after. The audit recorded 20 of 20 surviving; its breaks were not recovered, so this is a rebuild, not a re-run of them |
| `1ce99d5` at 2026-11-12: 16 rules from 20 marker lines | **16 rules: hit. Marker lines: 25, not 20: miss** |
| `33b26ea` at 2026-12-14: 20 rules from 22 marker lines | **20 rules: hit. Marker lines: 29, not 22: miss** |
| The ten existing tests: rewrite only where a decision changed the rule | 4 rewritten, each with a comment naming the decision; none deleted |

**Why the marker-line predictions missed.** The predicted figures were the old script's line counts, carried over
by mistake. Listed on `33b26ea` at 2026-12-14: the new script adds 8 marker lines that the old one left undated
(after-report:182, application-tailor:116, gauntlet:186, governance-adoption-campaign:22, plan-gate:229 and 266,
scope-fence:163, claude-ai-custom-instructions:250; finding OS-2), and drops 1 that the old one misdated
(project-doctrine-block:111, dated 2026-10-13 from a date inside the sentence above it; its paragraph is dated
2026-10-29, so it is 46 days old, not stale; finding OS-6). 22 + 8 − 1 = 29.

## Departures from the pre-registration, stated

- M1 said "a file that is not empty". The fix treats a file holding only headings as empty, so the existing test
  ("# Corrections log" alone is zero rows, exit 0) still holds. Prose, or a table without a Date column, exits 2.
- The mutation runner first counted a case that already failed in its control run as a catch: 5 false catches
  (adversarial-verify rule 9). Fixed before any result was recorded. Breaks now count only cases that pass in the
  control, and the runner copies the whole repository so the control is clean.

## Limits

- **CA-3's third clause and the end of CA-5's title were not recovered**, so they are not tested.
- **M5, the marker words.** `*candidate*` still matches `**candidate**`. So a sentence about a hardening idea
  (architecture-contract:156), which the CB-4 row says is not a rule, is still listed.
- **A bulleted list with no blank lines is one rule** (D-U1b, read literally).
- **Old log rows stay inferred.** An outside auditor in an old row still counts as session-caught (M4). On
  2026-12-14 the library's log reads 12 rows, all inferred, all session-caught; the fantasy project's log reads 42,
  the same counts as the old script.
- **The guard does not run `test_qa_loop.py` or the mutation runner.** Checked: `guard_essentials.sh` names
  neither. Not changed here, because it sits next to Unit 3 (guard).
- **Cost of the unit was not measured.** This session has no meter; `get_session` showed only the five-hour
  status "allowed". The owner's usage page is the source.
