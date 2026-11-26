"""Hidden acceptance tests for round 2 (tags + search). The agents never see this file."""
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
    except SystemExit as e:
        return e.code


def listing(capsys, *extra):
    capsys.readouterr()
    run(["list", *extra])
    return [l for l in capsys.readouterr().out.splitlines() if l.strip()]


def ids(capsys, query, *extra):
    lines = listing(capsys, "--where", query, *extra)
    if lines == ["Nothing to do."]:
        return []
    return sorted(int(l.split(".")[0]) for l in lines)


def raw(env):
    return json.loads(env.read_text(encoding="utf-8")) if env.exists() else []


@pytest.fixture
def sample():
    run(["add", "Pay rent", "--due", "2026-12-01", "--tag", "home", "--tag", "money"])   # 1
    run(["add", "Water plants", "--due", "2026-11-20", "--every", "weekly", "--tag", "home"])  # 2 overdue, repeat
    run(["add", "Write report", "--due", "2026-11-26", "--tag", "work"])                 # 3 due today
    run(["add", "Call mom"])                                                             # 4 no due, no tags
    run(["add", "Buy rent gift", "--tag", "money"])                                      # 5 no due
    run(["add", "Old work", "--due", "2026-11-01", "--tag", "work"])                     # 6
    run(["done", "6"])                                                                   # 6 done


# ---------- 1-3. tags ----------

def test_tags_shown_in_order(capsys):
    run(["add", "Pay rent", "--due", "2026-12-01", "--tag", "home", "--tag", "money"])
    assert listing(capsys) == ["1. [ ] Pay rent #home #money (due 2026-12-01)"]


def test_tags_with_repeat_and_overdue(capsys):
    run(["add", "Water", "--due", "2026-11-20", "--every", "weekly", "--tag", "home"])
    assert listing(capsys) == ["1. [ ] Water #home (due 2026-11-20) (every weekly) (overdue)"]


def test_duplicate_tag_stored_once(capsys):
    run(["add", "A", "--tag", "x", "--tag", "x"])
    assert listing(capsys) == ["1. [ ] A #x"]


@pytest.mark.parametrize("bad", ["Home", "two words", "a" * 21, "", "tag!", "#home"])
def test_invalid_tag_on_add(bad, capsys, env):
    code = run(["add", "A", "--tag", bad])
    assert code == 2
    assert "invalid tag" in capsys.readouterr().err.lower()
    assert raw(env) == []


def test_tag_limits_ok(capsys):
    assert run(["add", "A", "--tag", "a" * 20, "--tag", "q3-2026"]) == 0
    assert listing(capsys) == [f"1. [ ] A #{'a' * 20} #q3-2026"]


def test_tag_and_untag_commands(capsys):
    run(["add", "A", "--tag", "x"])
    assert run(["tag", "1", "y", "z", "x"]) == 0
    assert listing(capsys) == ["1. [ ] A #x #y #z"]
    assert run(["untag", "1", "y", "nope"]) == 0
    assert listing(capsys) == ["1. [ ] A #x #z"]


def test_tag_unknown_id(capsys):
    assert run(["tag", "9", "x"]) == 1
    assert "no task with id 9" in capsys.readouterr().err.lower()


def test_tag_invalid_name_saves_nothing(capsys, env):
    run(["add", "A", "--tag", "x"])
    before = raw(env)
    assert run(["tag", "1", "ok", "Bad"]) == 2
    assert "invalid tag" in capsys.readouterr().err.lower()
    assert raw(env) == before


# ---------- 4. search ----------

def test_where_tag(capsys, sample):
    assert ids(capsys, "tag:home") == [1, 2]


def test_where_title_case_insensitive(capsys, sample):
    assert ids(capsys, "title~RENT") == [1, 5]


def test_where_title_quoted(capsys, sample):
    assert ids(capsys, 'title~"pay rent"') == [1]


def test_where_title_quoted_operator_words(capsys):
    run(["add", "this and that"])
    run(["add", "this or that"])
    assert ids(capsys, 'title~"and that"') == [1]


def test_where_due_comparisons(capsys, sample):
    assert ids(capsys, "due<2026-12-01") == [2, 3]
    assert ids(capsys, "due<=2026-12-01") == [1, 2, 3]
    assert ids(capsys, "due=today") == [3]
    assert ids(capsys, "due>today") == [1]
    assert ids(capsys, "due>=tomorrow") == [1]


def test_where_no_due_never_matches_due(capsys, sample):
    assert 4 not in ids(capsys, "due>2000-01-01")
    assert ids(capsys, "not due<2026-12-01") == [1, 4, 5]


def test_where_overdue_and_repeat(capsys, sample):
    assert ids(capsys, "overdue") == [2]
    assert ids(capsys, "repeat") == [2]


def test_where_done_needs_all(capsys, sample):
    assert ids(capsys, "done") == []
    assert ids(capsys, "done", "--all") == [6]
    assert ids(capsys, "tag:work", "--all") == [3, 6]


def test_where_precedence_and_over_or(capsys, sample):
    # tag:work or (tag:home and tag:money)
    assert ids(capsys, "tag:work or tag:home and tag:money") == [1, 3]


def test_where_parentheses(capsys, sample):
    # (tag:work or tag:home) and tag:money
    assert ids(capsys, "(tag:work or tag:home) and tag:money") == [1]


def test_where_not_binds_tightest(capsys, sample):
    # (not tag:home) and tag:money
    assert ids(capsys, "not tag:home and tag:money") == [5]


def test_where_implicit_and(capsys, sample):
    assert ids(capsys, "tag:home overdue") == [2]
    assert ids(capsys, "tag:money not tag:home") == [5]


def test_where_keywords_case_insensitive(capsys, sample):
    assert ids(capsys, "tag:work OR tag:home AND tag:money") == [1, 3]
    assert ids(capsys, "NOT tag:home And Not tag:work") == [4, 5]


def test_where_nested(capsys, sample):
    assert ids(capsys, "not (tag:home or (tag:work and due=today))") == [4, 5]


def test_where_combines_with_overdue_flag(capsys, sample):
    assert ids(capsys, "tag:home", "--overdue") == [2]


def test_where_nothing_matches(capsys, sample):
    assert listing(capsys, "--where", "tag:nope") == ["Nothing to do."]


@pytest.mark.parametrize("bad", [
    "colour:red", "due<2026-13-01", "due<soon", "(tag:home", "tag:home)",
    "tag:home and", "or tag:home", "not", "", "tag:",
])
def test_where_invalid_query(bad, capsys):
    run(["add", "A", "--tag", "home"])
    capsys.readouterr()
    assert run(["list", "--where", bad]) == 2
    assert "invalid query" in capsys.readouterr().err.lower()


# ---------- 5/6 ----------

def test_repeat_keeps_tags(capsys):
    run(["add", "Water", "--due", "2026-12-01", "--every", "weekly", "--tag", "home", "--tag", "garden"])
    run(["done", "1"])
    assert listing(capsys) == ["2. [ ] Water #home #garden (due 2026-12-08) (every weekly)"]


def test_old_file_without_tags(capsys, env):
    env.write_text(json.dumps([
        {"id": 1, "title": "Old", "done": False},
        {"id": 2, "title": "Mid", "done": False, "due": "2026-12-01", "every": None},
    ]), encoding="utf-8")
    assert listing(capsys) == ["2. [ ] Mid (due 2026-12-01)", "1. [ ] Old"]
    assert run(["tag", "1", "x"]) == 0
    assert ids(capsys, "tag:x") == [1]
