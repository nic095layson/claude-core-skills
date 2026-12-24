#!/usr/bin/env bash
# guard_essentials.sh — the no-regression guard.
#
# Asserts every property the 2026-08-11 integrity audit and the 2026-08-12
# pre-merge validation established as essential. Run it BEFORE an operation to
# take a baseline and AFTER to prove nothing was lost. Exit 0 = all hold.
#
# Why this exists: INC-11 lost a validated feature because a change was verified
# against the wrong baseline. A merge that "looks additive" is not proof. This
# script is the proof, and it fails loudly.
#
# Usage: bash .claude/skills/diagnostics-and-tooling/scripts/guard_essentials.sh
set -u
cd "$(git rev-parse --show-toplevel)" || exit 2
FAIL=0
ok()   { printf "  ok    %s\n" "$*"; }
bad()  { printf "  FAIL  %s\n" "$*"; FAIL=1; }
have() { grep -qF "$2" "$1" 2>/dev/null; }

echo "== guard_essentials =="

# --- 1. Every skill still lints ------------------------------------------
n=0; f=0
for d in .claude/skills/*/; do
  n=$((n+1))
  bash .claude/skills/diagnostics-and-tooling/scripts/lint_skill.sh "$d" 2>/dev/null | tail -1 | grep -q "RESULT: PASS" || { f=$((f+1)); bad "lint: $(basename "$d")"; }
done
[ "$f" -eq 0 ] && ok "lint: $n/$n skills PASS"

# --- 2. Governor mechanisms present (INC-9 patch) ------------------------
A=.claude/skills/adversarial-verify/SKILL.md
P=.claude/skills/plan-gate/SKILL.md
R=.claude/skills/after-report/SKILL.md
G=.claude/skills/gauntlet/SKILL.md
# whitespace-normalized: line wraps must not create false failures (2026-08-12)
chk() { python3 - "$1" "$2" "$3" <<'PY'
import re,sys
try: t=re.sub(r'\s+',' ',open(sys.argv[1],encoding='utf-8').read())
except Exception: sys.exit(1)
sys.exit(0 if re.sub(r'\s+',' ',sys.argv[2]) in t else 1)
PY
if [ $? -eq 0 ]; then ok "$3"; else bad "$3 — MISSING from $1"; fi; }

chk "$A" "Gap provenance"                                  "adversarial-verify: gap provenance"
chk "$A" "NOT-ATTEMPTED"                                   "adversarial-verify: NOT-ATTEMPTED state"
chk "$A" "The grade is binary"                             "adversarial-verify: binary-grade rule"
chk "$A" "6. The gap audit"                                "adversarial-verify: Step 6"
chk "$A" "no load-bearing gap remains"                     "adversarial-verify: Acceptance wired"
chk "$A" "needs a receipt"                                 "adversarial-verify: rule 6 receipt law"
chk "$A" "Mechanizing the arithmetic does not verify the inputs" "adversarial-verify: rule 7 loophole closed"
chk "$A" "The pass is proportional"                        "adversarial-verify: proportionality valve"
chk "$P" "Stopping the conversion"                         "plan-gate: stop-the-conversion rule"
chk "$P" "A cheap unknown never becomes an assumption"     "plan-gate: cheap-unknown clause"
chk "$P" "No ceremony on trivia"                           "plan-gate: anti-ceremony valve"
chk "$P" "The sizing test — the compressed form is earned, not chosen" "plan-gate: sizing test (INC-2026-08-19-01 D1)"
chk "$P" "emitted as its own turn content before the first" "plan-gate: gate-emitted-pre-work rule (D2)"
chk "$P" "Mandatory, not optional, for any phase whose expected observation depends on a source outside the" "plan-gate: branch rules mandatory when externally dependent"
chk "$G" "Named firing covers shape, not just load"      "gauntlet: shape-aware named firing"
chk "$R" "Quoting a source that states the claim"          "after-report: SUPPORTED basis rule"
chk "$R" "in scope and unverified"                         "after-report: Bounds split"
chk "$G" "plan-gate before acting"                         "gauntlet: the sequence"
chk "$G" "Triage first"                                    "gauntlet: triage valve"

# --- 3. Instructions block: GAUNTLET + receipt law survive ---------------
I=instructions/claude-ai-custom-instructions.md
BLOCK=$(awk '/^---- BEGIN PASTE ----$/{f=1;next} /^---- END PASTE ----$/{f=0} f' "$I" 2>/dev/null)
printf '%s' "$BLOCK" | grep -q "GAUNTLET"        && ok "instructions: GAUNTLET in paste block" || bad "instructions: GAUNTLET MISSING"
printf '%s' "$BLOCK" | grep -q "needs a receipt" && ok "instructions: receipt law in paste block" || bad "instructions: receipt law MISSING"
printf '%s' "$BLOCK" | grep -q "never from recall" && ok "instructions: aggregates law in paste block" || bad "instructions: aggregates law MISSING"
CH=$(printf '%s\n' "$BLOCK" | wc -c)
grep -q "$(printf "%s" "$CH" | sed 's/\(.\)\(...\)$/\1,\2/')" "$I" && ok "instructions: stated char count matches measured ($CH)" \
  || bad "instructions: stated char count disagrees with measured ($CH)"

# --- 4. Descriptions unchanged in shape (trigger surface) ----------------
python3 - <<'PY'
import re,glob,sys
bad=0
for p in sorted(glob.glob('.claude/skills/*/SKILL.md')):
    t=open(p,encoding='utf-8').read()
    m=re.match(r'\A---\s*\n(.*?)\n---\s*\n',t,re.DOTALL)
    if not m: print("  FAIL  no frontmatter: %s"%p); bad=1; continue
    try:
        import yaml; fm=yaml.safe_load(m.group(1))
    except Exception as e:
        print("  FAIL  frontmatter unparseable: %s"%p); bad=1; continue
    d=(fm or {}).get('description','') or ''
    if len(d.strip())>1024: print("  FAIL  description >1024 (INC-3): %s"%p); bad=1
print("  ok    descriptions: all parse, all <=1024 chars" if not bad else "")
sys.exit(bad)
PY
[ $? -eq 0 ] || FAIL=1

# --- 5. Ledger integrity: no duplicate keys ------------------------------
# The char class MUST include "-": ledger Rule 3 (2026-08-12) mints date keys
# like INC-2026-08-19-01, and the original class stopped at the first hyphen, so
# every date key collapsed to "INC-2026". The first date key passed; the SECOND
# would have reported a duplicate that does not exist. Caught 2026-08-20 by
# probing the check instead of trusting its PASS (CLAUDE.md: a failing check
# earns the same scrutiny as a failing artifact — so does a passing one).
dup=$(grep -oE "^### (INC|DEAD|DRIFT)-[0-9A-Za-z-]+" .claude/LESSONS.md 2>/dev/null | sort | uniq -d)
[ -z "$dup" ] && ok "ledger: no duplicate keys" || bad "ledger: DUPLICATE KEYS -> $dup"

# --- 6. Nothing deleted vs main ------------------------------------------
# Compare against the MERGE-BASE, not origin/main's tip. Against the tip, every
# file main gained after this branch started reads as "deleted here" — a false
# alarm that trained me to ignore a real one. The question is what THIS branch
# removed, and merge-base is the only baseline that answers it.
if git rev-parse --verify -q origin/main >/dev/null; then
  base=$(git merge-base HEAD origin/main 2>/dev/null)
  # Include the WORKING TREE and the index, not just committed history. The first
  # version compared "$base"..HEAD only, so a staged deletion passed clean until
  # after it was committed — the guard was blind exactly when it mattered most.
  DEL=$( { git diff --diff-filter=D --name-only "$base"..HEAD;
           git diff --diff-filter=D --name-only HEAD;
           git diff --cached --diff-filter=D --name-only HEAD; } 2>/dev/null | sort -u )
  ACK=.guard-acknowledged-deletions
  unack=""
  for f in $DEL; do
    grep -qE "^[[:space:]]*${f//./\.}([[:space:]]|#|$)" "$ACK" 2>/dev/null || unack="$unack $f"
  done
  nd=$(printf '%s\n' $DEL | grep -c . || true)
  if [ -z "$(echo $unack)" ]; then
    [ "$nd" -eq 0 ] && ok "no files deleted" || ok "$nd deletion(s), all acknowledged in $ACK"
  else
    bad "UNACKNOWLEDGED DELETION(S):"; for f in $unack; do echo "        $f"; done
  fi
  r=$(git diff --diff-filter=R --name-only "$base"..HEAD 2>/dev/null | wc -l)
  [ "$r" -eq 0 ] && ok "no files renamed vs merge-base" || bad "$r files renamed vs merge-base"
  behind=$(git rev-list --count HEAD..origin/main 2>/dev/null)
  [ "$behind" -eq 0 ] && ok "branch is current with origin/main" || bad "branch is BEHIND origin/main by $behind commit(s) — merge main before trusting this run"
  # Model names in this branch's commit messages (system test 2026-12-23, finding 4; doctrine rule 6). The same
  # pattern as the pre-tool check (hooks/turngate.py MODEL_NAME_RX). A commit already pushed is not rewritten: it
  # is acknowledged by its full hash in .guard-acknowledged-model-names instead, like a deletion.
  MN=$(git log --format='%H%x1f%B%x1e' "$base"..HEAD 2>/dev/null | python3 -c '
import re, sys
sys.path.insert(0, "hooks"); sys.dont_write_bytecode = True
from turngate import MODEL_NAME_RX
ack = set()
try:
    ack = set(l.split()[0] for l in open(".guard-acknowledged-model-names") if l.strip() and not l.startswith("#"))
except OSError:
    pass
for rec in sys.stdin.read().split("\x1e"):
    if "\x1f" in rec:
        sha, body = rec.strip().split("\x1f", 1)
        if MODEL_NAME_RX.search(body) and sha not in ack:
            print(sha[:10])
' 2>&1)
  if [ -z "$MN" ]; then ok "commits on this branch name no model (or are acknowledged in .guard-acknowledged-model-names)"
  else bad "commit message(s) on this branch name a model (doctrine rule 6):"; for c in $MN; do echo "        $c"; done; fi
fi

# --- 7. JSON + shell validity --------------------------------------------
jb=0; for f in evals/*.json; do python3 -c "import json;json.load(open('$f'))" 2>/dev/null || { bad "invalid JSON: $f"; jb=1; }; done
[ "$jb" -eq 0 ] && ok "evals: all JSON valid"
sb=0; for f in hooks/*.sh .claude/skills/*/scripts/*.sh; do [ -f "$f" ] || continue; bash -n "$f" 2>/dev/null || { bad "shell syntax: $f"; sb=1; }; done
[ "$sb" -eq 0 ] && ok "hooks/scripts: shell syntax valid"

# --- 8. Enforcement pack + doctrine carrier (INC-2026-10-13-01) -----------
# A promise with no mechanism was the incident; these assert the mechanism stays wired.
python3 - <<'PY' 2>/dev/null && ok "enforcement pack: .claude/settings.json wires trigger, Stop gate, compaction hook" || bad "enforcement pack: .claude/settings.json missing or unwired"
import json
h=json.load(open('.claude/settings.json'))['hooks']
def has(ev,frag): return any(frag in x['command'] for e in h.get(ev,[]) for x in e['hooks'])
assert has('UserPromptSubmit','governance-trigger') and has('Stop','governance-enforce') and has('SessionStart','session-doctrine') and has('PreToolUse','scope-fence-reminder') and has('PreToolUse','turn-gates-pretool')
PY
python3 hooks/selftest-governance-classify.py >/dev/null 2>&1 && ok "enforcement pack: classifier + Stop-gate fixture passes" || bad "enforcement pack: classifier fixture FAILS (run hooks/selftest-governance-classify.py)"
python3 hooks/selftest-turn-gates.py >/dev/null 2>&1 && ok "enforcement pack: turn-gates table passes (merge gate, Stop gate, plan-shown advisory, receipt gate)" || bad "enforcement pack: turn-gates table FAILS (run hooks/selftest-turn-gates.py --only-failing)"
bash hooks/selftest-receipt-law.sh >/dev/null 2>&1 && ok "enforcement pack: receipt gate's own selftest passes (hooks/selftest-receipt-law.sh, 15 cases)" || bad "enforcement pack: receipt gate's selftest FAILS (run bash hooks/selftest-receipt-law.sh)"
python3 hooks/selftest-mutations.py >/dev/null 2>&1 && ok "enforcement pack: every deliberate break of the turn gates and the receipt gate is caught by the table (hooks/selftest-mutations.py)" || bad "enforcement pack: a deliberate break of the turn gates or the receipt gate SURVIVES or is STALE, or the unchanged hooks fail the table (run hooks/selftest-mutations.py)"
python3 .claude/skills/red-team/scripts/registry_check.py --root . >/dev/null 2>&1 && ok "red team: every hand-set value in hooks/ is registered and unchanged (redteam/constants_registry.json)" || bad "red team: hooks/ constants DRIFTED from redteam/constants_registry.json or are unregistered (run registry_check.py --root .; re-register with a status, do not just overwrite)"
python3 - <<'PY' 2>/dev/null && ok "doctrine block: CLAUDE.md copy equals instructions/project-doctrine-block.md" || bad "doctrine block: CLAUDE.md copy DRIFTED from instructions/project-doctrine-block.md"
import re,sys
def blk(p):
    t=open(p,encoding='utf-8').read(); m=re.search(r'---- BEGIN BLOCK ----\n(.*?)\n---- END BLOCK ----',t,re.S)
    return re.sub(r'\s+',' ',m.group(1)).strip() if m else None
a=blk('instructions/project-doctrine-block.md'); b=blk('CLAUDE.md'); sys.exit(0 if a and a==b else 1)
PY

# --- 9. Plugin twin of the pack (INC-2026-10-13-01, later the same day) --------
# plugin/core-governance/scripts/* are copies of hooks/*. Two packs that disagree is the
# drift failure this ledger keeps recording; a copy that drifts fails here. Since 2026-11-16 (finding SF-6) the
# list is computed, not typed: EVERY file of the plugin's scripts that has a twin in hooks/ is compared, and the
# plugin must hold every file the two wiring files run and every file those import or run (the table's --needs).
pp=0; pn=0
for p in plugin/core-governance/scripts/*; do
  [ -f "$p" ] || continue; f=$(basename "$p"); [ -f "hooks/$f" ] || continue; pn=$((pn+1))
  cmp -s "hooks/$f" "$p" || { bad "plugin parity: $p differs from hooks/$f"; pp=1; }
done
[ "$pn" -gt 0 ] || { bad "plugin parity: plugin/core-governance/scripts holds no copy of hooks/"; pp=1; }
[ "$pp" -eq 0 ] && ok "plugin parity: all $pn scripts that have a twin in hooks/ are byte-identical to it"
# What a project needs beside its hooks (the wired scripts, what they import or run, the self-tests of those),
# computed from both wiring files over hooks/; the plugin must hold every one of them.
pneed=$(python3 hooks/selftest-turn-gates.py --needs --wiring .claude/settings.json --wiring plugin/core-governance/hooks/hooks.json 2>&1)
prc=$?; pm=""
for f in $(printf '%s\n' "$pneed" | grep '|' | cut -d'|' -f1); do
  [ -f "plugin/core-governance/scripts/$f" ] || pm="$pm $f"
done
if [ "$prc" -ne 0 ]; then bad "hooks/: a file the wiring runs or imports is missing:"; printf '%s\n' "$pneed" | grep -vE '\| (wired|imported|run|tests)[^|]*$' | sed 's/^/        /'
elif [ -n "$pm" ]; then bad "plugin: missing from plugin/core-governance/scripts (the wiring runs, imports or tests it):$pm"
else ok "plugin: holds every file the wiring runs, imports or tests ($(printf '%s\n' "$pneed" | grep -c '|') files, computed)"; fi
python3 - <<'PY2' 2>/dev/null && ok "plugin: hooks.json wrapped in \"hooks\", every command via \${CLAUDE_PLUGIN_ROOT} and the defer wrapper" || bad "plugin: hooks/hooks.json missing, unwrapped, or a command bypasses run-unless-project-wired.sh"
import json
h=json.load(open('plugin/core-governance/hooks/hooks.json'))['hooks']
cmds=[x['command'] for e in ('SessionStart','UserPromptSubmit','PreToolUse','Stop') for g in h[e] for x in g['hooks']]
assert len(cmds)==8 and all('${CLAUDE_PLUGIN_ROOT}' in c and 'run-unless-project-wired.sh' in c for c in cmds)
for need in ('governance-trigger.py','governance-enforce.py','session-doctrine.sh','receipt-law-stop-gate.sh','plan-gate-first-write-reminder.sh','scope-fence-reminder.sh','turn-gates-pretool.py'):
    assert any(need in c for c in cmds), need
PY2
[ -x plugin/core-governance/scripts/run-unless-project-wired.sh ] && ok "plugin: defer wrapper present and executable" || bad "plugin: scripts/run-unless-project-wired.sh missing or not executable"
bash plugin/core-governance/scripts/selftest-wrapper.sh >/dev/null 2>&1 && ok "plugin: wrapper self-test passes (yields only local + project-wired)" || bad "plugin: selftest-wrapper.sh FAILS (run it for the case)"
if command -v claude >/dev/null 2>&1; then
  claude plugin validate --strict plugin/core-governance >/dev/null 2>&1 && ok "plugin: claude plugin validate --strict passes" || bad "plugin: claude plugin validate --strict FAILS"
  claude plugin validate --strict . >/dev/null 2>&1 && ok "marketplace: claude plugin validate --strict passes" || bad "marketplace: .claude-plugin/marketplace.json validate --strict FAILS"
else
  ok "plugin/marketplace validate: SKIPPED — no claude CLI on this machine (parity and shape still checked above)"
fi

echo "== RESULT: $([ $FAIL -eq 0 ] && echo PASS || echo FAIL) =="
exit $FAIL
