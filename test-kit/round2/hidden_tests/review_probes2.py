"""Code-review probes for round 2: spec rules the 41 hidden tests don't cover.

Written while round 2 was running (after reading only the plain arm's query.py), applied
identically to every arm. They count toward "bugs shipped", not the pre-registered score.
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


def test_probe_tag_command_dedupes(capsys):
    # Spec 1: "The same tag given twice is stored once" (applies to stored tags).
    run(["add", "A"])
    run(["tag", "1", "x", "x"])
    assert lines(capsys) == ["1. [ ] A #x"]


def test_probe_untag_invalid_name(capsys):
    # Spec 2: "Invalid tag name: same rule as above" for tag AND untag.
    run(["add", "A", "--tag", "x"])
    capsys.readouterr()
    assert run(["untag", "1", "Bad"]) == 2
    assert "invalid tag" in capsys.readouterr().err.lower()


def test_probe_untag_unknown_id(capsys):
    assert run(["untag", "7", "x"]) == 1
    assert "no task with id 7" in capsys.readouterr().err.lower()


def test_probe_quoted_title_with_parens(capsys):
    run(["add", "call (urgent) mom"])
    run(["add", "other"])
    assert lines(capsys, "--where", 'title~"(urgent)"') == ["1. [ ] call (urgent) mom"]


@pytest.mark.parametrize("bad", ["()", "tag:home and and tag:x", "tag:home or or tag:x"])
def test_probe_more_invalid_queries(bad, capsys):
    run(["add", "A", "--tag", "home"])
    capsys.readouterr()
    assert run(["list", "--where", bad]) == 2
    assert "invalid query" in capsys.readouterr().err.lower()


def test_probe_double_not(capsys):
    run(["add", "A", "--tag", "x"])
    run(["add", "B"])
    assert [l.split(".")[0] for l in lines(capsys, "--where", "not not tag:x")] == ["1"]
