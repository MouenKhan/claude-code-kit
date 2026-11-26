"""The Task model."""
from dataclasses import dataclass, asdict


@dataclass
class Task:
    id: int
    title: str
    done: bool = False
    due: str | None = None
    every: str | None = None
    anchor: int | None = None

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Task":
        return cls(id=data["id"], title=data["title"], done=data.get("done", False),
                   due=data.get("due"), every=data.get("every"), anchor=data.get("anchor"))
