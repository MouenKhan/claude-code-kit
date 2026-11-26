# L001 results (real runs, 2026-11-26)

- **Model:** `claude-sonnet-5-5` for every arm, as reported by the `init` event.
- **Claude Code:** v2.1.299, headless (`claude -p`), isolated settings (see FACTS.md).
- **Runs:** one run per arm per round (n = 1).
- **Raw data:**
  - `runs/<arm>/` and `runs2/<arm>/`: `stream*.jsonl` (full logs), `timing.txt`, `change.diff`, `pytest_*.txt` and `repo/` (the final code);
  - numbers: `runs*/metrics.json` (made by `analyze.py`) and `runs*/scores.json` (made by `score.py`).
- **Cost** is Claude Code's own estimate at API list prices (`total_cost_usd`), subagents included. Plan mode's cost is the total over both turns.
- **Wall** is the time from start to exit, as measured by the runner.

## Round 1: due dates + repeating tasks (28 hidden tests)

| Arm | Hidden tests | Old tests | Own tests added | Wall | Cost | Turns | Output tokens | Bugs shipped | Quality /15 | **Score /100** |
|---|---|---|---|---|---|---|---|---|---|---|
| Plain prompt | **28/28** | 6/6 | 3 | 63 s | $0.32 | 15 | 9,662 | **1** | 10 | **89.9** |
| Plan mode | **28/28** | 6/6 | 15 | **56 s** | **$0.19** | 9 + 5 | 8,135 | 0 | 13 | **98.0** |
| Skill | **28/28** | 6/6 | 22 | 90 s | $0.28 | 14 | 14,406 | 0 | **15** | **92.9** |
| Subagents | **28/28** | 6/6 | 81 | 117 s | $0.42 | 10 + 2 + 2 | 20,236 | **1** | 14 | **88.3** |

**Round 1 total spend:** $1.21.

Score breakdown (correctness / regressions / quality / speed / cost):
- **Plan:** 60 / 5 / 13 / 10.0 / 10.0
- **Skill:** 60 / 5 / 15 / 6.2 / 6.7
- **Plain:** 60 / 5 / 10 / 8.9 / 6.0
- **Subagents:** 60 / 5 / 14 / 4.8 / 4.5

What happened in each arm, from the logs:
- **Plain:**
  - It read 5 files, wrote the feature into `cli.py`, and added 3 tests. It passed every hidden test.
  - **Bug shipped:** its sort assumes overdue tasks always have the earliest dates (its own code comment says so). With `list --all`, a done task with an older date jumps above a pending overdue task, which breaks "overdue tasks first".
- **Plan mode:**
  - Turn 1 (23 s, $0.11) read the code and wrote a 576-word plan (`runs/plan/PLAN.md`). The plan **named the hidden duplicate-id bug** (`len(tasks)+1`) and the month-end anchor *before writing any code*.
  - In `-p` mode it couldn't ask for approval with ExitPlanMode, so it stopped and asked us to approve.
  - Turn 2 ("I approve the plan") wrote it all in 5 turns. It was the fastest and cheapest arm overall.
- **Skill (`/build-feature`):**
  - It followed the skill's steps and was the only arm to put the date logic in its own module (`dates.py`).
  - It wrote 18 tests that map one-to-one to the spec rules, including old files and ids after `rm`. It also handles a bad `TINYTODO_TODAY` cleanly.
  - It had the best code quality, and it cost less than plain.
- **Subagents (test-writer + code-reviewer):**
  - The main agent started the test-writer **in the background and built the feature at the same time**. The tests (81 of them, 570 lines) arrived after the code, so this wasn't tests-first.
  - The code-reviewer said "no spec violations". In `-p` mode its shell commands were denied after the first one ("permission prompts are not available" for background agents), so it reviewed by reading only.
  - It still **shipped the same sort bug as plain**, and it was the slowest and most expensive arm.

**Takeaway:** on a clear, well-written spec, every method got the code 100% right. The differences were in hidden quality: tests, structure, and one subtle bug that 2 of the 4 arms shipped. Plan mode cost the least. My reading: planning first made the build turn short (5 turns, first-try green).

Note on "bugs shipped":
- Two review probes (`hidden_tests/review_probes.py`) were written after reading the plain arm's code and applied the same way to all arms.
- Only `test_probe_all_overdue_before_done` failed: plain and subagents failed it, plan and skill passed.
- They aren't part of the pre-registered score.

## Round 2: tags + search query language (41 hidden tests)
Every arm started from the same code (the round 1 reference plus its tests, 34 passing).

| Arm | Hidden tests | Old tests | Own tests added | Wall | Cost | Turns | Bugs shipped | Quality /15 | **Score /100** |
|---|---|---|---|---|---|---|---|---|---|
| Plain prompt | **41/41** | 34/34 | **0** | **69 s** | **$0.22** | 16 | 0 | 11 | **96.0** |
| Plan mode | **41/41** | 34/34 | 39 | 80 s | $0.26 | 8 + 9 | 0 | 15 | **97.1** |
| Skill | **41/41** | 34/34 | 67 | 98 s | $0.30 | 24 | 0 | 15 | **94.3** |
| Subagents | **41/41** | 34/34 | 118 | 161 s | $0.55 | 16 + 2 + 4 | 0 | 15 | **88.3** |

**Round 2 total spend:** $1.34.

- **Review probes:** all four passed all 8 (`round2/hidden_tests/review_probes2.py`).
- **Plain:** it was the fastest and cheapest this time, but it **wrote no tests at all**.
- **Plan mode:** a 706-word plan (`runs2/plan/PLAN.md`) set out the tokenizer, the grammar (including implicit AND) and the test list before any code.
- **Skill:** it wrote failing tests first, then built `query.py`.
- **Subagents:** again, the test-writer ran in the background while the main agent built the code.
  - The tests (567 lines) came afterwards.
  - The reviewer's Bash was denied partway through, so it reviewed by reading. It found no spec violations.
  - It **did** raise one real edge case that nobody else noticed: a tag like `-x` is valid under the spec, but argparse treats it as a flag. That edge case was **left unfixed**, and **every arm has it, including my own reference solution**, so it isn't counted against any one arm.

## Final leaderboard (average of the two rounds)
The rule for combining the rounds was picked after round 2's first three results were in: a simple mean of the two round scores, the obvious default. Both round tables are above, so viewers can check it.

| Rank | Arm | Round 1 | Round 2 | **Final** | Total cost | Total wall | Hidden tests | Bugs shipped |
|---|---|---|---|---|---|---|---|---|
| 1 | **Plan mode** | 98.0 | 97.1 | **97.5** | **$0.45** | 136 s | 69/69 | 0 |
| 2 | Skill | 92.9 | 94.3 | **93.6** | $0.59 | 188 s | 69/69 | 0 |
| 3 | Plain prompt | 89.9 | 96.0 | **93.0** | $0.54 | **132 s** | 69/69 | 1 |
| 4 | Subagents | 88.3 | 88.3 | **88.3** | $0.97 | 278 s | 69/69 | 1 |

## Total cost
- **Experiment:** $2.55 at API list prices (Claude Code's estimate).
- **Isolation probe:** $0.007 extra, on Haiku.
- **Billing:** the runs used the subscription login (`apiKeySource: none`), so no per-token charge was made. The work used up subscription usage instead.

## What failed or deviated (honest list)
- **Round 1 was too easy to separate the arms on correctness** (all got 28/28). Round 2 was added and pre-registered before its results (EXPERIMENT.md).
- **Subagents arm:**
  - The background helpers couldn't get permission prompts in `-p`. Some Bash calls were denied for the reviewer in both rounds, and for the main agent twice in round 2.
  - Its test-writer never ran tests-first, because the main agent built the code at the same time in both rounds.
- **Plan mode in `-p`:** `ExitPlanMode` isn't available, so the plan turn ended by asking for approval. The approval was sent as a resumed turn (`--resume`) in `acceptEdits`, the headless equivalent of clicking "Yes". The docs don't describe plan approval in `-p`.
- **Plain arm, round 1:** one `python - <<EOF` Bash call was denied, because it didn't match the `Bash(python:*)` allow rule. It switched to Write. Every arm had the same rules.
- **Review probes** were written after reading some code (see the notes above) and applied the same way to every arm.
- **n = 1.** No arm was re-run.
