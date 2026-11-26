# tinytodo

A tiny command-line todo list. Tasks are stored in `todo.json`
(or the file named by the `TINYTODO_FILE` environment variable).

```
python -m tinytodo add "Buy milk"
python -m tinytodo add "Pay rent" --due 2026-12-01
python -m tinytodo add "Water plants" --due tomorrow --every weekly
python -m tinytodo list          # pending tasks
python -m tinytodo list --all    # include done tasks
python -m tinytodo list --overdue
python -m tinytodo done 1
python -m tinytodo rm 1
```

Run the tests with `python -m pytest -q`.
