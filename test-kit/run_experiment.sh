#!/usr/bin/env bash
# L001: run the 4 arms one after another (sequential, so wall times are comparable).
# Usage: [ROUND=2] bash run_experiment.sh [arm ...]   (default: plain plan skill subagents)
set -u
R="$(cd "$(dirname "$0")" && pwd)"
ARMS=("$@"); [ ${#ARMS[@]} -eq 0 ] && ARMS=(plain plan skill subagents)
ROUND="${ROUND:-1}"
if [ "$ROUND" = 2 ]; then
  STARTER="$R/round2/starter"; HIDDEN="$R/round2/hidden_tests/test_acceptance2.py"; RUNS="$R/runs2"
  ORIG=("$R/round2/starter/tests/test_basic.py" "$R/round2/starter/tests/test_due_repeat.py")
else
  STARTER="$R/starter"; HIDDEN="$R/hidden_tests/test_acceptance.py"; RUNS="$R/runs"
  ORIG=("$R/starter/tests/test_basic.py")
fi
BASE="Implement the feature described in ISSUE.md. Make sure the existing tests still pass."
SUB_EXTRA=" Use subagents: first have the test-writer subagent write tests from ISSUE.md, then implement the feature yourself, then have the code-reviewer subagent check your work against ISSUE.md and fix anything it finds."
TOOLS="Read,Glob,Grep,Edit,Write,Agent,Task,Skill,Bash(python:*),Bash(python -m pytest:*),Bash(git diff:*),Bash(git status:*),Bash(ls:*)"
COMMON=(--model sonnet --setting-sources project,local --strict-mcp-config --output-format stream-json --verbose --allowedTools "$TOOLS")
export PYTHONDONTWRITEBYTECODE=1

for arm in "${ARMS[@]}"; do
  D="$RUNS/$arm"; rm -rf "$D"; mkdir -p "$D"; REPO="$D/repo"
  cp -r "$STARTER" "$REPO"
  [ -d "$R/arm-config/$arm/.claude" ] && cp -r "$R/arm-config/$arm/.claude" "$REPO/"
  ( cd "$REPO" && git init -q && git config user.email l001@local && git config user.name l001 \
    && git add -A && git commit -qm "starter" )
  cd "$REPO"
  echo "=== $arm start $(date -Iseconds)" | tee "$D/timing.txt"
  t0=$(date +%s)
  case "$arm" in
    plain)
      claude -p "$BASE" "${COMMON[@]}" --permission-mode acceptEdits --max-budget-usd 3 > "$D/stream.jsonl" 2> "$D/stderr.txt" ;;
    plan)
      claude -p "$BASE" "${COMMON[@]}" --permission-mode plan --max-budget-usd 1.5 > "$D/stream_plan.jsonl" 2> "$D/stderr_plan.txt"
      t1=$(date +%s); echo "plan turn: $((t1-t0)) s" >> "$D/timing.txt"
      SID=$(python -c "import json,sys
for l in open(sys.argv[1],encoding='utf-8'):
    try: d=json.loads(l)
    except: continue
    if d.get('session_id'): print(d['session_id']); break" "$D/stream_plan.jsonl")
      echo "session: $SID" >> "$D/timing.txt"
      claude -p "I approve the plan. Implement it now." --resume "$SID" "${COMMON[@]}" --permission-mode acceptEdits --max-budget-usd 3 > "$D/stream.jsonl" 2> "$D/stderr.txt" ;;
    skill)
      claude -p "/build-feature $BASE" "${COMMON[@]}" --permission-mode acceptEdits --max-budget-usd 3 > "$D/stream.jsonl" 2> "$D/stderr.txt" ;;
    subagents)
      claude -p "$BASE$SUB_EXTRA" "${COMMON[@]}" --permission-mode acceptEdits --max-budget-usd 3 > "$D/stream.jsonl" 2> "$D/stderr.txt" ;;
  esac
  echo "exit: $?" >> "$D/timing.txt"
  echo "wall: $(( $(date +%s) - t0 )) s" | tee -a "$D/timing.txt"
  # capture the change
  git add -A >/dev/null 2>&1; git diff --cached --stat > "$D/diffstat.txt"; git diff --cached > "$D/change.diff"
  # arm's own test suite
  python -m pytest -q -p no:cacheprovider > "$D/pytest_own.txt" 2>&1
  # scoring: hidden acceptance tests + the ORIGINAL 6 tests (in case the arm edited them)
  mkdir -p tests/_eval && cp "$HIDDEN" tests/_eval/test_hidden.py
  for f in "${ORIG[@]}"; do cp "$f" "tests/_eval/orig_$(basename "$f")"; done
  python -m pytest -q -p no:cacheprovider -rf tests/_eval/test_hidden.py > "$D/pytest_hidden.txt" 2>&1
  python -m pytest -q -p no:cacheprovider tests/_eval/orig_*.py > "$D/pytest_original.txt" 2>&1
  rm -rf tests/_eval
  echo "=== $arm done: $(tail -1 "$D/pytest_hidden.txt")"
done
echo ALL DONE
