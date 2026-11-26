"""Apply the fixed scoring from EXPERIMENT.md to runs*/metrics.json + quality.json.

Score /100 = correctness 60 (hidden pass rate) + no-regressions 5 + quality 15 (rubric /15)
           + speed 10 (fastest = 10, others 10*fastest/theirs) + cost 10 (same, by cost).
Usage: python score.py runs   |   python score.py runs2
"""
import json
import sys
from pathlib import Path

R = Path(__file__).parent
runs = R / (sys.argv[1] if len(sys.argv) > 1 else "runs")
metrics = json.loads((runs / "metrics.json").read_text(encoding="utf-8"))
quality = json.loads((runs / "quality.json").read_text(encoding="utf-8"))

hidden_total = {k: (m["hidden"]["passed"] + m["hidden"]["failed"] + m["hidden"]["errors"]) for k, m in metrics.items()}
total = max(hidden_total.values())
orig_total = max(m["original"]["passed"] + m["original"]["failed"] for m in metrics.values())
fastest = min(m["wall_s"] for m in metrics.values())
cheapest = min(m["cost_usd"] for m in metrics.values())

rows = {}
for arm, m in metrics.items():
    q = quality[arm]
    qsum = sum(q["rubric"].values())  # 5 items x 0-3 = 15
    corr = 60 * m["hidden"]["passed"] / total
    reg = 5 if m["original"]["passed"] == orig_total else 0
    spd = 10 * fastest / m["wall_s"]
    cst = 10 * cheapest / m["cost_usd"]
    rows[arm] = {
        "hidden": f'{m["hidden"]["passed"]}/{total}',
        "original": f'{m["original"]["passed"]}/{orig_total}',
        "wall_s": m["wall_s"], "cost_usd": round(m["cost_usd"], 3),
        "bugs_shipped": q["bugs_shipped"],
        "pts": {"correctness": round(corr, 1), "regressions": reg, "quality": qsum,
                "speed": round(spd, 1), "cost": round(cst, 1)},
        "score": round(corr + reg + qsum + spd + cst, 1),
    }
(runs / "scores.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
print(f"{'arm':10} {'score':>6} {'hidden':>7} {'bugs':>5} {'wall':>6} {'cost':>7}  pts")
for arm, r in sorted(rows.items(), key=lambda kv: -kv[1]["score"]):
    print(f"{arm:10} {r['score']:>6} {r['hidden']:>7} {r['bugs_shipped']:>5} {r['wall_s']:>5}s ${r['cost_usd']:>6}  {r['pts']}")
