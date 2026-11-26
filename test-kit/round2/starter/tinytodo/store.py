"""Load and save tasks as JSON."""
import json
import os
from pathlib import Path

from .models import Task

DEFAULT_FILE = "todo.json"


def data_path() -> Path:
    return Path(os.environ.get("TINYTODO_FILE", DEFAULT_FILE))


def load() -> list[Task]:
    path = data_path()
    if not path.exists():
        return []
    raw = json.loads(path.read_text(encoding="utf-8"))
    return [Task.from_dict(item) for item in raw]


def save(tasks: list[Task]) -> None:
    path = data_path()
    path.write_text(
        json.dumps([t.to_dict() for t in tasks], indent=2), encoding="utf-8"
    )
