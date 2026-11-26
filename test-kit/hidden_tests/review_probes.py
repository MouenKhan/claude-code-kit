"""Code-review probes for round 1: spec rules the 28 hidden tests don't cover.

Added after reading the plain arm's code (2026-11-26). They are applied identically to every arm.
They count toward "bugs shipped", not toward the pre-registered score.
"""
import pytest

from tinytodo.cli import main


@pytest.fixture(autouse=True)
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("TINYTODO_FILE", str(tmp_path / "todo.json"))
    monkeypatch.setenv("TINYTODO_TODAY", "2026-11-26")


def run(argv):
    try:
        return main(argv)
    except SystemExit as e:
        return e.code


def lines(capsys, *args):
    capsys.readouterr()
    run(["list", *args])
    return [l for l in capsys.readouterr().out.splitlines() if l.strip()]


def test_probe_all_overdue_before_done(capsys):
    # Spec: "Order: overdue tasks first, then by due date". A done task is never overdue.
    run(["add", "Old done", "--due", "2026-11-10"])   # 1
    run(["add", "Late", "--due", "2026-11-20"])       # 2 overdue
    run(["done", "1"])
    assert lines(capsys, "--all") == [
        "2. [ ] Late (due 2026-11-20) (overdue)",
        "1. [x] Old done (due 2026-11-10)",
    ]


def test_probe_overdue_with_all_still_pending_only(capsys):
    # Spec: "list --overdue shows only pending overdue tasks".
    run(["add", "Old done", "--due", "2026-11-10"])
    run(["add", "Late", "--due", "2026-11-20"])
    run(["done", "1"])
    assert lines(capsys, "--overdue", "--all") == ["2. [ ] Late (due 2026-11-20) (overdue)"]
