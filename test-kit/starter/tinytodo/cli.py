"""Command line interface: python -m tinytodo <command> ..."""
import argparse
import sys

from . import store
from .models import Task


def _find(tasks: list[Task], task_id: int) -> Task | None:
    for t in tasks:
        if t.id == task_id:
            return t
    return None


def cmd_add(args) -> int:
    tasks = store.load()
    task = Task(id=len(tasks) + 1, title=args.title)
    tasks.append(task)
    store.save(tasks)
    print(f"Added {task.id}. {task.title}")
    return 0


def cmd_list(args) -> int:
    tasks = store.load()
    shown = tasks if args.all else [t for t in tasks if not t.done]
    if not shown:
        print("Nothing to do.")
        return 0
    for t in shown:
        mark = "x" if t.done else " "
        print(f"{t.id}. [{mark}] {t.title}")
    return 0


def cmd_done(args) -> int:
    tasks = store.load()
    task = _find(tasks, args.id)
    if task is None:
        print(f"No task with id {args.id}", file=sys.stderr)
        return 1
    task.done = True
    store.save(tasks)
    print(f"Done {task.id}. {task.title}")
    return 0


def cmd_rm(args) -> int:
    tasks = store.load()
    task = _find(tasks, args.id)
    if task is None:
        print(f"No task with id {args.id}", file=sys.stderr)
        return 1
    tasks.remove(task)
    store.save(tasks)
    print(f"Removed {task.id}. {task.title}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="tinytodo")
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add", help="add a task")
    p_add.add_argument("title")
    p_add.set_defaults(func=cmd_add)

    p_list = sub.add_parser("list", help="list tasks")
    p_list.add_argument("--all", action="store_true", help="include done tasks")
    p_list.set_defaults(func=cmd_list)

    p_done = sub.add_parser("done", help="mark a task done")
    p_done.add_argument("id", type=int)
    p_done.set_defaults(func=cmd_done)

    p_rm = sub.add_parser("rm", help="remove a task")
    p_rm.add_argument("id", type=int)
    p_rm.set_defaults(func=cmd_rm)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
