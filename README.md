# The kit: plan mode vs a skill vs subagents

These are the exact files from the video "I Tested Plan Mode vs Skills vs Subagents in Claude Code".

There are two parts:
- **`use-in-your-project/`** holds the skill and the two subagents. Copy them into your own project.
- **`test-kit/`** holds everything you need to run the same test yourself: the starter app, the spec, the hidden tests, and the run and scoring scripts.

---

## 1. Use the skill and the subagents

Copy the `.claude` folder from `use-in-your-project/` into the root of your project:

```
your-project/
└─ .claude/
   ├─ skills/build-feature/SKILL.md      the skill: rules → tests first → build → check
   └─ agents/
      ├─ test-writer.md                  writes tests from a spec, never touches source code
      └─ code-reviewer.md                read + run only, reports real bugs, can't edit
```

To use the skill, start a message with `/build-feature` and describe the feature, or point it at a spec:

```
/build-feature Implement the feature described in ISSUE.md.
```

To use the subagents, ask for them by name:

```
Use subagents: first have the test-writer subagent write tests from ISSUE.md,
then implement the feature yourself, then have the code-reviewer subagent check
your work against ISSUE.md and fix anything it finds.
```

Commit the `.claude` folder, and everyone on your team gets the skill and the subagents too.

> **What the video found:** for a job this size, **plan mode first, then the skill** was the best combo.
> Press Shift+Tab until you see plan mode on, or start one message with `/plan`. Read the plan, fix it if needed
> (Ctrl+G opens the plan in your editor), approve it, then build with `/build-feature`.

---

## 2. Run the test yourself

You need:
- Python 3.10+ with pytest;
- git;
- bash (on Windows, Git Bash works);
- Claude Code (`claude` on your PATH).

```
cd test-kit
bash run_experiment.sh                 # round 1: due dates + repeating tasks (28 hidden tests)
ROUND=2 bash run_experiment.sh         # round 2: tags + a search language (41 hidden tests)
bash run_experiment.sh plan skill      # only some methods
```

For each method, the script:
1. copies the starter into a fresh git repo under `runs/<method>/repo`;
2. adds that method's `.claude` files (from `arm-config/`);
3. runs Claude Code headless on the same prompt: *"Implement the feature described in ISSUE.md. Make sure the existing tests still pass."*;
4. **after** the run, copies in the hidden tests and scores them. Claude never sees them.

The 4 methods:

| Method | How it runs |
|---|---|
| `plain` | one prompt |
| `plan` | `--permission-mode plan` writes a plan, then "I approve the plan. Implement it now." in the same session |
| `skill` | `/build-feature` + the prompt |
| `subagents` | the prompt + "use the test-writer, then build, then the code-reviewer" |

Then turn the logs into numbers:

```
python analyze.py runs        # time, cost, turns, tests -> runs/metrics.json
python score.py runs          # score /100 -> runs/scores.json   (use runs2 for round 2)
```

`score.py` also needs `runs/quality.json`, which is the code-quality rubric. You fill it in by hand after reading each method's code. The 5 items are scored 0–3 each and are listed in `EXPERIMENT.md`. Use this format:

```json
{ "plain": { "rubric": { "readable": 2, "dates": 2, "errors": 3, "own_tests": 1, "compat": 3 }, "bugs_shipped": 1 }, "plan": { ... } }
```

**Scoring (/100):**
- 60 for the hidden tests;
- 15 for code quality;
- 10 for speed;
- 10 for cost;
- 5 for not breaking the old tests.

Costs are Claude Code's own estimate at API prices. On a subscription, you pay in usage limits instead.

`hidden_tests/review_probes.py` holds the two extra checks for the sorting bug the video shows: an old done task listed above a late one. Run them the same way as the hidden tests.

---

## What's in `test-kit/`

| Path | What it is |
|---|---|
| `starter/` | round 1 starting code: tinytodo, ~100 lines, 6 tests, with the spec in `ISSUE.md` |
| `hidden_tests/` | round 1 hidden tests (28) + review probes |
| `round2/starter/` | round 2 starting code (round 1 finished) + the tags/search spec |
| `round2/hidden_tests/` | round 2 hidden tests (41) + review probes |
| `arm-config/` | the `.claude` files each method gets |
| `run_experiment.sh` | runs the methods |
| `analyze.py` | runs → metrics |
| `score.py` | metrics → score |
| `EXPERIMENT.md` | the plan and the scoring, written before any run |
| `RESULTS.md` | my numbers, so you can compare with yours |

This was one run of each, so your results will be different. That's the point: run it and see.
