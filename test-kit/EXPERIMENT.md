# L001 experiment: plain prompt vs plan mode vs skill vs subagents

Written **before** any run (2026-11-26), so the scoring can't be bent to fit the results.

## The task (identical for all 4 arms)
- **Starting repo:** `starter/`, a tiny Python todo CLI called `tinytodo` (about 100 lines, 6 passing tests), committed to git.
- **Spec:** `starter/ISSUE.md`: due dates, repeating tasks (daily/weekly/monthly), overdue sorting, a `--overdue` filter, and "don't break anything".
- **Built-in traps** (natural ones that real specs have; not mentioned to any arm):
  - **Month-end anchor:** Jan 31 → Feb 28 → Mar 31. The naive approach drifts to the 28th.
  - **Overdue roll-forward:** the next date must be after today.
  - **Strict date format:** `20261201` and `2026-1-5` must be rejected. Python's `date.fromisoformat` accepts the first.
  - **Error text:** errors must contain `invalid repeat`, but argparse `choices=` prints "invalid choice".
  - **`done` twice** must not create a second copy of a repeating task.
  - **A pre-existing bug:** `id = len(tasks) + 1` gives duplicate ids after `rm`. The spec says "every task must always have a unique id".
  - **Old `todo.json` files** must still load.
- **Hidden tests:** `hidden_tests/test_acceptance.py`, 28 tests. No arm sees them; they are copied in only after a run ends.
  - A reference solution (`reference/`) passes 34/34 (6 old + 28 hidden), which proves the tests match the spec.
  - The untouched starter passes 2/28.

## The 4 arms
Every arm uses:
- the same base prompt: **"Implement the feature described in ISSUE.md. Make sure the existing tests still pass."**;
- model `sonnet`;
- `--permission-mode acceptEdits`;
- the same `--allowedTools`;
- `--setting-sources project,local --strict-mcp-config`, so none of my personal plugins, skills, hooks or CLAUDE.md leak in (checked with a probe run: only built-in skills and agents load).

| Arm | How it's run |
|---|---|
| **1. Plain prompt** | One `claude -p "<base prompt>"`. |
| **2. Plan mode** | Turn 1: `--permission-mode plan` with the base prompt → Claude only writes a plan. Turn 2: `--resume` the same session in `acceptEdits` with "I approve the plan. Implement it now." That's the real approve-the-plan flow, done headless. |
| **3. Skill** | Repo has `.claude/skills/build-feature/SKILL.md`: a generic "spec → rule list → tests first → build → self-check" skill with no task-specific hints. Prompt: `/build-feature <base prompt>`. |
| **4. Subagents** | Repo has `.claude/agents/test-writer.md` and `.claude/agents/code-reviewer.md` (generic). Prompt: base prompt + "Use subagents: first have the test-writer subagent write tests from ISSUE.md, then implement the feature yourself, then have the code-reviewer subagent check your work against ISSUE.md and fix anything it finds." |

## What we measure (from `--output-format stream-json`)
- **Wall time** (start to exit) and `duration_ms`.
- **Cost:** `total_cost_usd`. This is Claude Code's client-side estimate at API prices and includes subagents. For plan mode it's the total over both turns.
- **Tokens:** from the per-model usage.
- **Turns:** `num_turns`.
- **Tool calls:** counted from the stream.

## Scoring (fixed now)
**Score out of 100:**
- **Correctness, 60 pts:** hidden tests passed / 28 × 60. This is what the user actually gets.
- **No regressions, 5 pts:** all 6 original tests still pass, else 0.
- **Code quality, 15 pts:** a fixed rubric of 0–3 each for 5 items, scaled to 15:
  1. readable structure (small functions, clear names);
  2. date logic isolated and correct by design;
  3. error handling (exit codes, nothing saved on error);
  4. the arm's own tests: coverage of the spec rules;
  5. backward compatibility handled explicitly.
- **Speed, 10 pts:** fastest arm = 10; the others get 10 × fastest / theirs.
- **Cost, 10 pts:** cheapest arm = 10; the others get 10 × cheapest / theirs.

**Bugs found on review:** every hidden-test failure is grouped by root cause and checked by reading the code, so one root cause = one bug. That gives "bugs shipped" per arm (lower is better). It's shown on the scoreboard but not double-counted in the score.

## Budget
- **Estimate:** about $1–2 per arm, so $4–8 in total.
- **Caps:** `--max-budget-usd 3` on each call (plan mode: 1.5 for planning + 3 for building).
- **Fallback:** if the total passes about $10, stop and report rather than re-running.

## Honesty rules
- One run per arm (n = 1). The video must say so: "one run each; your results will vary".
- If an arm fails, crashes or hits a cap, record it as is. No retries unless the harness itself broke (not the model), and any retry is written down.

---

## Round 2 (added 2026-11-26 after round 1, BEFORE any round 2 results)
**Why:** in round 1 all 4 arms passed 28/28 hidden tests in 56–117 s. That task was too easy to separate them on correctness. It's still a real finding (plain is enough for a well-specified small feature), so it stays in the video as "round 1".

- **Task:** `round2/ISSUE.md`. Tags (validation, `tag`/`untag` commands, display) plus a **search query language** for `list --where`. It has terms, `not`/`and`/`or`, precedence, implicit AND, parentheses, quoted text, case-insensitive keywords, no-due semantics, and invalid-query errors.
- **Starting repo:** `round2/starter/` is the round 1 reference solution plus the round 1 tests as visible tests (34 passing). It's identical for all arms, so round 1 differences don't carry over.
- **Hidden tests:** `round2/hidden_tests/test_acceptance2.py`, 41 tests.
  - The round 2 reference solution passes 75/75 (34 old + 41 new).
  - The untouched starter passes 0/41.
- **Everything else is unchanged:** same arms, same prompts, the same skill and subagent files, the same model, flags and caps, and the same scoring formula. Regressions are checked against the 34 starter tests. The runner is `run_round.sh` (`ROUND=2`), and results go in `runs2/`.
