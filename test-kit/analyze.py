"""Pull the real numbers out of each arm's stream-json logs -> runs/metrics.json + a table."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

R = Path(__file__).parent
RUNS = sys.argv[1] if len(sys.argv) > 1 else "runs"
ARMS = ["plain", "plan", "skill", "subagents"]


def results(path: Path):
    out, tools, sub_tools, models = [], Counter(), Counter(), set()
    if not path.exists():
        return out, tools, sub_tools, models
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        if d.get("type") == "result":
            out.append(d)
        if d.get("type") == "system" and d.get("subtype") == "init":
            models.add(d.get("model"))
        if d.get("type") == "assistant":
            for block in d.get("message", {}).get("content", []):
                if block.get("type") == "tool_use":
                    name = block["name"]
                    if name == "Skill":
                        name = f"Skill({block.get('input', {}).get('skill', '?')})"
                    if name in ("Agent", "Task"):
                        name = f"Agent({block.get('input', {}).get('subagent_type', '?')})"
                    (sub_tools if d.get("parent_tool_use_id") else tools)[name] += 1
    return out, tools, sub_tools, models


def pytest_counts(path: Path):
    if not path.exists():
        return None
    text = path.read_text(encoding="utf-8", errors="replace")
    passed = sum(int(n) for n in re.findall(r"(\d+) passed", text[-400:]))
    failed = sum(int(n) for n in re.findall(r"(\d+) failed", text[-400:]))
    errors = sum(int(n) for n in re.findall(r"(\d+) errors?", text[-400:]))
    return {"passed": passed, "failed": failed, "errors": errors}


def tokens(res):
    tot = Counter()
    for m in (res.get("modelUsage") or {}).values():
        for k in ("inputTokens", "outputTokens", "cacheReadInputTokens", "cacheCreationInputTokens"):
            tot[k] += m.get(k, 0) or 0
    return dict(tot)


def main():
    metrics = {}
    for arm in ARMS:
        d = R / RUNS / arm
        if not d.exists():
            continue
        m = {"arm": arm}
        streams = [d / "stream_plan.jsonl", d / "stream.jsonl"] if arm == "plan" else [d / "stream.jsonl"]
        all_res, tools, sub_tools, models = [], Counter(), Counter(), set()
        for s in streams:
            r, t, st, mo = results(s)
            all_res += r
            tools += t
            sub_tools += st
            models |= mo
        last = all_res[-1] if all_res else {}
        m["models"] = sorted(x for x in models if x)
        m["subtype"] = [r.get("subtype") for r in all_res]
        m["is_error"] = [r.get("is_error") for r in all_res]
        # resume reports the whole conversation's cost, so the last result is the total
        m["cost_usd"] = last.get("total_cost_usd")
        m["cost_per_call"] = [r.get("total_cost_usd") for r in all_res]
        m["duration_ms_sum"] = sum(r.get("duration_ms", 0) or 0 for r in all_res)
        m["num_turns"] = [r.get("num_turns") for r in all_res]
        m["tokens_last_call"] = tokens(last)
        m["tokens_per_call"] = [tokens(r) for r in all_res]
        m["model_usage_last"] = {k: {kk: v.get(kk) for kk in ("inputTokens", "outputTokens", "cacheReadInputTokens", "cacheCreationInputTokens", "costUSD")} for k, v in (last.get("modelUsage") or {}).items()}
        m["tool_calls_main"] = dict(tools)
        m["tool_calls_subagents"] = dict(sub_tools)
        timing = (d / "timing.txt").read_text(encoding="utf-8") if (d / "timing.txt").exists() else ""
        w = re.search(r"wall: (\d+) s", timing)
        m["wall_s"] = int(w.group(1)) if w else None
        m["hidden"] = pytest_counts(d / "pytest_hidden.txt")
        m["original"] = pytest_counts(d / "pytest_original.txt")
        m["own_suite"] = pytest_counts(d / "pytest_own.txt")
        ds = (d / "diffstat.txt").read_text(encoding="utf-8") if (d / "diffstat.txt").exists() else ""
        m["diffstat"] = ds.strip().splitlines()[-1] if ds.strip() else ""
        metrics[arm] = m
    (R / RUNS / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(f"{'arm':10} {'hidden':>7} {'orig':>5} {'own':>9} {'wall s':>7} {'cost $':>7} {'turns':>10}")
    for arm, m in metrics.items():
        h, o, own = m["hidden"] or {}, m["original"] or {}, m["own_suite"] or {}
        ht = sum(h.get(k, 0) for k in ("passed", "failed", "errors")) or "?"
        ot = sum(o.get(k, 0) for k in ("passed", "failed", "errors")) or "?"
        print(f"{arm:10} {h.get('passed', '?'):>4}/{ht} {o.get('passed', '?'):>3}/{ot} "
              f"{own.get('passed', '?'):>4}p/{own.get('failed', '?')}f {m['wall_s'] or '?':>7} "
              f"{(m['cost_usd'] or 0):>7.2f} {str(m['num_turns']):>10}")


if __name__ == "__main__":
    sys.exit(main())
