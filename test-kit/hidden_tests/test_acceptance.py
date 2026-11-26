"""Hidden acceptance tests for ISSUE.md. The agents never see this file.

Copied into each arm's repo AFTER the run, then: python -m pytest -q tests/hidden
"""
import json

import pytest

from tinytodo.cli import main


@pytest.fixture(autouse=True)
def env(tmp_path, monkeypatch):
    path = tmp_path / "todo.json"
    monkeypatch.setenv("TINYTODO_FILE", str(path))
    monkeypatch.setenv("TINYTODO_TODAY", "2026-11-26")
    return path


def run(argv):
    try:
        return main(argv)
    except SystemExit as e:  # argparse errors exit instead of returning
        return e.code


def listing(capsys, *extra):
    capsys.readouterr()
    run(["list", *extra])
    return [l for l in capsys.readouterr().out.splitlines() if l.strip()]


def raw(env):
    return json.loads(env.read_text(encoding="utf-8")) if env.exists() else []


def set_today(monkeypatch, day):
    monkeypatch.setenv("TINYTODO_TODAY", day)


# ---------- 1. due dates ----------

def test_due_date_shown(capsys):
    assert run(["add", "Pay rent", "--due", "2026-12-01"]) == 0
    assert listing(capsys) == ["1. [ ] Pay rent (due 2026-12-01)"]


def test_due_today_and_tomorrow(capsys):
    run(["add", "A", "--due", "today"])
    run(["add", "B", "--due", "tomorrow"])
    assert listing(capsys) == ["1. [ ] A (due 2026-11-26)", "2. [ ] B (due 2026-11-27)"]


@pytest.mark.parametrize("bad", ["2026-02-30", "12/01/2026", "soon", "20261201", "2026-1-5"])
def test_invalid_date_rejected(bad, capsys, env):
    code = run(["add", "X", "--due", bad])
    err = capsys.readouterr().err
    assert code == 2
    assert "invalid date" in err.lower()
    assert raw(env) == []


def test_no_due_has_no_suffix(capsys):
    run(["add", "Plain"])
    assert listing(capsys) == ["1. [ ] Plain"]


# ---------- 2. repeating tasks ----------

def test_every_shown(capsys):
    run(["add", "Water", "--due", "2026-12-01", "--every", "weekly"])
    assert listing(capsys) == ["1. [ ] Water (due 2026-12-01) (every weekly)"]


def test_every_without_due_starts_today(capsys):
    run(["add", "Stretch", "--every", "daily"])
    assert listing(capsys) == ["1. [ ] Stretch (due 2026-11-26) (every daily)"]


def test_invalid_repeat_rejected(capsys, env):
    code = run(["add", "X", "--due", "2026-12-01", "--every", "yearly"])
    assert code == 2
    assert "invalid repeat" in capsys.readouterr().err.lower()
    assert raw(env) == []


# ---------- 3. completing repeating tasks ----------

def _due_of_pending(capsys):
    lines = listing(capsys)
    assert len(lines) == 1, lines
    return lines[0]


def test_done_weekly_creates_next(capsys):
    run(["add", "Water", "--due", "2026-12-01", "--every", "weekly"])
    assert run(["done", "1"]) == 0
    assert _due_of_pending(capsys) == "2. [ ] Water (due 2026-12-08) (every weekly)"


def test_done_daily_due_today(capsys):
    run(["add", "Pills", "--due", "2026-11-26", "--every", "daily"])
    run(["done", "1"])
    assert "(due 2026-11-27)" in _due_of_pending(capsys)


def test_overdue_daily_rolls_forward(capsys):
    run(["add", "Pills", "--due", "2026-11-20", "--every", "daily"])
    run(["done", "1"])
    assert "(due 2026-11-27)" in _due_of_pending(capsys)


def test_overdue_weekly_stays_on_weekday(capsys):
    run(["add", "Bins", "--due", "2026-11-01", "--every", "weekly"])
    run(["done", "1"])
    assert "(due 2026-11-29)" in _due_of_pending(capsys)


def test_monthly_month_end_keeps_anchor(capsys, monkeypatch):
    set_today(monkeypatch, "2026-01-20")
    run(["add", "Invoice", "--due", "2026-01-31", "--every", "monthly"])
    run(["done", "1"])
    assert "(due 2026-02-28)" in _due_of_pending(capsys)
    run(["done", "2"])
    assert "(due 2026-03-31)" in _due_of_pending(capsys)
    run(["done", "3"])
    assert "(due 2026-04-30)" in _due_of_pending(capsys)


def test_monthly_leap_year(capsys, monkeypatch):
    set_today(monkeypatch, "2028-01-10")
    run(["add", "Invoice", "--due", "2028-01-31", "--every", "monthly"])
    run(["done", "1"])
    assert "(due 2028-02-29)" in _due_of_pending(capsys)


def test_monthly_overdue_uses_anchor(capsys, monkeypatch):
    set_today(monkeypatch, "2026-03-05")
    run(["add", "Invoice", "--due", "2026-01-31", "--every", "monthly"])
    run(["done", "1"])
    assert "(due 2026-03-31)" in _due_of_pending(capsys)


def test_done_twice_does_not_duplicate(capsys, env):
    run(["add", "Water", "--due", "2026-12-01", "--every", "weekly"])
    run(["done", "1"])
    capsys.readouterr()
    code = run(["done", "1"])
    assert code == 1
    assert "already done" in capsys.readouterr().err.lower()
    assert len(raw(env)) == 2


def test_done_plain_task_creates_nothing(env):
    run(["add", "Once", "--due", "2026-12-01"])
    run(["done", "1"])
    assert len(raw(env)) == 1


# ---------- 4. listing ----------

def test_overdue_marker(capsys):
    run(["add", "Late", "--due", "2026-11-20"])
    run(["add", "LateDaily", "--due", "2026-11-25", "--every", "daily"])
    assert listing(capsys) == [
        "1. [ ] Late (due 2026-11-20) (overdue)",
        "2. [ ] LateDaily (due 2026-11-25) (every daily) (overdue)",
    ]


def test_order(capsys):
    run(["add", "A"])                          # 1 no due
    run(["add", "B", "--due", "2026-12-10"])   # 2
    run(["add", "C", "--due", "2026-11-20"])   # 3 overdue
    run(["add", "D", "--due", "2026-12-01"])   # 4
    run(["add", "E", "--due", "2026-11-10"])   # 5 overdue
    run(["add", "F", "--due", "2026-12-01"])   # 6 tie with D
    titles = [l.split("] ")[1].split(" ")[0] for l in listing(capsys)]
    assert titles == ["E", "C", "D", "F", "B", "A"]


def test_list_overdue_filter(capsys):
    run(["add", "A"])
    run(["add", "B", "--due", "2026-11-20"])
    run(["add", "C", "--due", "2026-12-01"])
    assert listing(capsys, "--overdue") == ["2. [ ] B (due 2026-11-20) (overdue)"]


def test_list_overdue_empty(capsys):
    run(["add", "C", "--due", "2026-12-01"])
    assert listing(capsys, "--overdue") == ["Nothing to do."]


def test_list_all_done_never_overdue(capsys):
    run(["add", "Late", "--due", "2026-11-20"])
    run(["done", "1"])
    assert listing(capsys, "--all") == ["1. [x] Late (due 2026-11-20)"]


# ---------- 5/6. compatibility and ids ----------

def test_old_file_still_loads(capsys, env):
    env.write_text(json.dumps([{"id": 1, "title": "Old", "done": False}]), encoding="utf-8")
    assert listing(capsys) == ["1. [ ] Old"]
    assert run(["add", "New", "--due", "2026-12-01"]) == 0
    assert run(["done", "1"]) == 0
    assert listing(capsys) == ["2. [ ] New (due 2026-12-01)"]


def test_ids_unique_after_rm(env):
    run(["add", "A"])
    run(["add", "B"])
    run(["rm", "1"])
    run(["add", "C"])
    ids = [t["id"] for t in raw(env)]
    assert len(ids) == len(set(ids)), ids


def test_ids_unique_after_rm_and_repeat(env):
    run(["add", "A", "--every", "daily"])
    run(["add", "B"])
    run(["add", "C"])
    run(["rm", "2"])
    run(["done", "1"])
    ids = [t["id"] for t in raw(env)]
    assert len(ids) == len(set(ids)), ids
