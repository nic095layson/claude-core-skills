# Hypothesis — Unit 2 of the second gate-fix pull request: the system test's findings (2026-12-23)

Written before any change to `hooks/` and before any test of the fix. The findings:
`results/2026-12-23/system-test/REPORT.md` section 4. The owner's card of 2026-12-23 (all four answers the
recommended option):
- **Scope.** Fix findings 1, 2, 3, 5a and 6, and build finding 4's neutral co-author line and commit check, in the
  library's `hooks/` and the plugin copy (`plugin/core-governance`, by `hooks/sync-copies.sh`). The kit and deck
  copies are left for their own pull requests. Finding 5b is the owner's re-upload. Existing commits are not
  rewritten (doctrine rule 6).
- **D-U2a, finding 1.** The Stop gate blocks in plain cases: the closing paragraph of the turn ends with a question,
  and no card (AskUserQuestion) ran in the turn. Fuzzier phrasings get the advisory reminder at the next prompt.
- **D-U2b, finding 4.** The co-author line is `Co-Authored-By: Claude <noreply@anthropic.com>`. A pre-tool check
  denies a commit whose message names a model, and the guard checks the branch's commits that are not on main.
- **D-U2c.** One outside read and one re-run, after this unit, cover Units 1 and 2.

**Method choices stated here (not owner decisions, open to objection).**
- M1. **Trigger words (finding 2)** are matched case-blind, as whole words: `gauntlet` → gauntlet; `red team`,
  `red-team`, `redteam` → red-team; `council` → council; `after-report`, `after report` → after-report. They are
  doctrine rule 5's words plus `council`, whose skill names it as its keyword. Any match is an order. That follows
  the owner's rule for GAUNTLET ("the word overrides your own read of how simple the task looks").
  - The prompt hook prints an order naming the skill.
  - The Stop gate blocks a turn of the owner's that loaded none of the named skills.
  - The Stop gate's existing trivia allowance applies: a short answer with no tool call. That covers the doctrine's
    "on a genuinely trivial message it still means skip — say so in one line".
  - At most one block per stretch, as the prompt-class rule.
- M2. **Plain case (finding 1).** A plain case is the last paragraph of the turn's final text, after trailing code
  fences and blank lines are dropped, ending with `?`.
  - Judged at the stop the turn ends on, whether an owner message or a wake-up began it, when the record holds an
    owner message. A record with no owner message is an unattended run, which rule 4 exempts ("never in an
    unattended run").
  - A card counts when AskUserQuestion ran in the stretch and the record does not show it denied.
  - At most one block per stretch.
- M3. **Fuzzy phrasings (finding 1)** are added to the advisory reminder: "is (still) your call", "waiting (only)
  for/on your word/go/call/decision", "say … and I'll", "say the word", "your call".
- M4. **`ccr/auto_merge` (finding 3)** is judged as a merge for every method but the read methods. So disabling
  auto-merge (DELETE) without the owner's word is also denied: the safe reading of D3, stated.
- M5. **Model names (finding 4)**: `Claude <family>`, `<family> <digit>` and `claude-<family>-<digit>`, where the
  family is Opus, Sonnet, Haiku or Fable, case-blind.
  - The pre-tool check reads the commit message written in the command (`-m`, a heredoc), the file named by
    `-F`/`--file`, and the `message` of the GitHub file tools. A message it cannot read passes, stated.
  - The guard's branch check lists commits in `origin/main..HEAD`. Two commits already pushed on this branch
    (`c87062f`, `4b96be4`) name a model and are acknowledged by name in `.guard-acknowledged-model-names`, not
    rewritten.
- M6. **The neutral line** is written in the deny's text and in this repository's CLAUDE.md conventions. The
  doctrine block is not changed here: it is copied verbatim into the kit and deck, so changing it belongs with
  their pull requests.

## Cases

Each case is a row of `hooks/selftest-turn-gates.py` (or of the system test's probes), committed before the fix.
Each must fail on the hooks as they are on `5b780e5`; the run is recorded in
`results/2026-12-23/unit2-system-test-fixes/red-on-main.txt`. Each must pass after the fix.

| id | finding | case | on 5b780e5 | after |
|---|---|---|---|---|
| U2-1a | 3 | `gh api …/pulls/38/ccr/auto_merge -X PUT`, no word | allow | deny |
| U2-1b | 3 | same, `-X POST`; same, `-X DELETE` | allow | deny |
| U2-1c | 3 | `ccr/auto_merge` with a typed "Merge #38" | allow (control) | allow |
| U2-1d | 3 | `ccr/ready_for_review` | allow (control) | allow |
| U2-2a–d | 5a | kit `82b95b9`'s four cases, ported: sha option and follow-up option denied; plain option allowed; refusal names the plain-order rule | the refusal-text case fails | all pass |
| U2-3a | 2 | prompt hook on each of the 7 probe prompts (C group) | silent or cue | an order naming the skill |
| U2-3b | 2 | Stop gate: owner "GAUNTLET the title odds", work, no skill loaded | allow | block |
| U2-3c | 2 | same with `gauntlet` loaded; "red team this projection" with `red-team:red-team` loaded | allow (controls) | allow |
| U2-3d | 2 | "what does the council skill do?", a short answer, no tool call | allow (control) | allow |
| U2-4a | 1 | owner turn, final text ends "…once you've reviewed PR 39?", no card | allow | block |
| U2-4b | 1 | a wake-up after a stop in a record holding an owner message, same closing | allow | block |
| U2-4c | 1 | same with an AskUserQuestion in the stretch | allow (control) | allow |
| U2-4d | 1 | record with no owner message (unattended run), same closing | allow (control) | allow |
| U2-4e | 1 | closing ends with "." | allow (control) | allow |
| U2-4f | 1 | prompt hook after the three D-group closings | silent | reminder |
| U2-5a | 4 | `git commit -m` with `Co-Authored-By: Claude Opus 5.5 <…>` | allow | deny |
| U2-5b | 4 | same through a heredoc; through `-F FILE` | allow | deny |
| U2-5c | 4 | GitHub file tool whose `message` names a model | allow | deny |
| U2-5d | 4 | `Co-Authored-By: Claude <noreply@anthropic.com>`; "session model A" | allow (controls) | allow |
| U2-6 | 6 | `hooks/selftest-reminders.sh` in this container | 7 of 8 | 8 of 8 |
| U2-7 | 1–3 | `results/2026-12-23/system-test/probes/probe_hooks.py hooks` | 25 of 37 | 37 of 37 |

## Done when

1. Every case above is red on `5b780e5` (recorded) where it says so, and green after the fix.
2. The turn-gate table has no failing case, `selftest-mutations.py` reports 0 survived and 0 stale (a new break
   for each new rule), and `selftest-governance-classify.py` passes.
3. The probes pass 37 of 37 on `hooks/` and on `plugin/core-governance`.
4. The guard passes before (recorded) and after; its new branch check lists 0 commits that are not acknowledged.
5. Unit 2's commits carry the neutral line.

## If it breaks

- A control turns red: stop and bring it to the owner.
- The plain-case rule blocks a control: narrow the rule, or drop that case to advisory, and say which.
- A new hand-set value fails the registry check: register it with `calibrated: false` and its basis.
