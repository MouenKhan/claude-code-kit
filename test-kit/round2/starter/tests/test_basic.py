import pytest

from tinytodo import store
from tinytodo.cli import main


@pytest.fixture(autouse=True)
def tmp_store(tmp_path, monkeypatch):
    monkeypatch.setenv("TINYTODO_FILE", str(tmp_path / "todo.json"))


def test_add_and_list(capsys):
    assert main(["add", "Buy milk"]) == 0
    assert main(["list"]) == 0
    out = capsys.readouterr().out
    assert "1. [ ] Buy milk" in out


def test_done_hides_from_list(capsys):
    main(["add", "A"])
    main(["add", "B"])
    assert main(["done", "1"]) == 0
    capsys.readouterr()
    main(["list"])
    out = capsys.readouterr().out
    assert "A" not in out
    assert "2. [ ] B" in out


def test_list_all_shows_done(capsys):
    main(["add", "A"])
    main(["done", "1"])
    capsys.readouterr()
    main(["list", "--all"])
    assert "1. [x] A" in capsys.readouterr().out


def test_done_unknown_id():
    assert main(["done", "42"]) == 1


def test_rm():
    main(["add", "A"])
    assert main(["rm", "1"]) == 0
    assert store.load() == []


def test_empty_list(capsys):
    main(["list"])
    assert "Nothing to do." in capsys.readouterr().out
