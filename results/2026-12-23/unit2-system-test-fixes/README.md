# Unit 2 of the second gate-fix PR: the system test's findings 1, 2, 3, 4, 5a and 6

Dated 2026-12-23 (work) to 2026-12-24 UTC (runs). Pre-registration:
`experiments/hypothesis-2026-12-23-system-test-fixes.md`, committed in `2aea6ca` with the red cases, before any fix.
Findings come from `results/2026-12-23/system-test/REPORT.md` on main. Session label: session model A.

## What changed

| Finding | Fix | Where |
|---|---|---|
| 1. A decision asked in text, not on a card | The Stop gate blocks once when the last paragraph ends in "?" and no card ran in the stretch (D-U2a). A decision left in a sentence ("your call", "say the word") gets the prompt hook's advisory reminder (M3) | `governance-enforce.py` `card_rule`, `turngate.py` `closing_question`, `govclass.py` `CARD_FUZZY_RX` |
| 2. Trigger words did not order their skill | GAUNTLET / red team / council / after-report order their skill at the prompt, and the Stop gate blocks once if none of them was loaded (M1; a short answer with no tool call passes) | `govclass.py` `TRIGGER_WORDS`, `named_skills`; `governance-trigger.py`; `governance-enforce.py` `named_skill_rule` |
| 3. `ccr/auto_merge` was not a merge route | `pulls/N/ccr/auto_merge` is a merge for every non-read method, DELETE included (M4) | `turngate.py` `API_MERGE_PATH`, fallback screens |
| 4. Model names in commit messages | Pre-tool deny when `-m`, a heredoc, a `-F` file or a GitHub file tool's message names a model. The neutral line is `Co-Authored-By: Claude <noreply@anthropic.com>` (D-U2b). A guard check covers this branch's commits; `c87062f` and `4b96be4` (pushed 2026-12-14) are acknowledged, not rewritten | `turngate.py` `model_name_in_message`, `turn-gates-pretool.py`, `guard_essentials.sh`, `.guard-acknowledged-model-names`, `CLAUDE.md` conventions |
| 5a. The merge refusal did not say how to word the option | The kit's plain-order sentence (kit `82b95b9`, red-team 2026-12-18 B2) ported into `REASON_MERGE_WORD` | `turngate.py` |
| 6. `selftest-reminders.sh` tested only the first copy of each program on PATH | Every copy is linked into the test bins, and the no-jq run uses its own PATH | `selftest-reminders.sh` |

The plugin copy (`plugin/core-governance/scripts/`) is byte-identical to `hooks/` and the plugin is now 0.1.7. Out of
scope (later PRs): the kit's and the deck's hook copies, the doctrine-block line, and finding 5b (the owner's re-upload).

## Results

| Check | Before (fix not applied) | After | Record |
|---|---|---|---|
| Unit 2 cases (35 pre-registered + 4 pins added after) | 22 fail, 13 pass (the 13 are controls and already-right cases) | 39/39 pass | `red-on-main.txt`, `green-after.txt` |
| Whole turn-gate table | — | 1484/1484 | `table-after.txt` |
| Breaks (`selftest-mutations.py`) | — | 594/594 caught, 0 survived, 0 stale (23 new U2B breaks) | `mutations-after.txt` |
| `selftest-reminders.sh` | 7/8 | 8/8 | both files |
| `selftest-governance-classify.py` | — | 45/45 | `green-after.txt` |
| System-test probes, `hooks/` and plugin `scripts/` | 25/37 each | 37/37 each | both files |
| Registry | PASS 524 | PASS 538 (12 new values, 2 new classifier values, 4 changed and re-noted) | `green-after.txt` |
| Guard | PASS, 45 checks, on a clean copy of main `5b780e5` | PASS, 46 checks (new: model-name branch check) | `guard-before-main.txt`, `guard-after.txt` |

## Surprises, said plainly

1. **The first guard before-run is contaminated** (`guard-before-contaminated.txt`, FAIL on two checks). It ran on the
   working tree at `2aea6ca` while the fix was being written. Its mutation FAIL is by design: the red cases were
   committed, so the control table fails. Its registry FAIL came from my edits during the run: the registry check on a
   clean copy of `2aea6ca` passes (524 = 524). A clean before-run on main `5b780e5` is in `guard-before-main.txt`.
2. **Two of my new Stop rules copy lines from the prompt-class rule.** This left 8 older breaks stale: 7 texts were
   now found more than once, and CL16's text was the merge pattern I changed. Each was widened with a line found only
   in its own rule. It removes the same rule as before, and all 8 are caught again.
3. **The new rules' copied allowances are not broken one by one.** These are the idle-wake skip and the one-retry
   shortcut in `named_skill_rule` and `card_rule`. Only their block-once limits have breaks (U2B22, U2B23). This is
   an open gap for the outside read.
4. **U2B08 survived at first**: no case had a trigger word together with a class match. Pin
   `u2_3a_trigger-word-with-a-class` was added after the fix and is not pre-registered. U2B16, U2B22 and U2B23 got
   pins the same way.
5. The registry entries for method choices M1–M5 cite decision id `U2-M` (the pre-registration's method choices).
   These are still open for the owner to calibrate.
