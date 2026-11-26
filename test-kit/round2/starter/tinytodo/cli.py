"""Command line interface: python -m tinytodo <command> ..."""
import argparse
import sys
from datetime import date

from . import dates, store
from .models import Task

REPEATS = ("daily", "weekly", "monthly")


def _next_id(tasks):
    return max((t.id for t in tasks), default=0) + 1


def _fmt(t, now):
    line = f"{t.id}. [{'x' if t.done else ' '}] {t.title}"
    if t.due:
        line += f" (due {t.due})"
    if t.every:
        line += f" (every {t.every})"
    if _overdue(t, now):
        line += " (overdue)"
    return line


def _overdue(t, now):
    return (not t.done) and t.due is not None and date.fromisoformat(t.due) < now


def _find(tasks: list[Task], task_id: int) -> Task | None:
    for t in tasks:
        if t.id == task_id:
            return t
    return None


def cmd_add(args) -> int:
    try:
        due = dates.parse_due(args.due) if args.due else None
    except ValueError:
        print(f"invalid date: {args.due}", file=sys.stderr)
        return 2
    if args.every is not None and args.every not in REPEATS:
        print(f"invalid repeat: {args.every}", file=sys.stderr)
        return 2
    if args.every and due is None:
        due = dates.today()
    tasks = store.load()
    task = Task(id=_next_id(tasks), title=args.title, due=due.isoformat() if due else None,
                every=args.every, anchor=due.day if args.every else None)
    tasks.append(task)
    store.save(tasks)
    print(f"Added {task.id}. {task.title}")
    return 0


def cmd_list(args) -> int:
    tasks = store.load()
    now = dates.today()
    shown = tasks if args.all else [t for t in tasks if not t.done]
    if args.overdue:
        shown = [t for t in shown if _overdue(t, now)]
    if not shown:
        print("Nothing to do.")
        return 0
    shown.sort(key=lambda t: (not _overdue(t, now), t.due is None, t.due or "", t.id))
    for t in shown:
        print(_fmt(t, now))
    return 0


def cmd_done(args) -> int:
    tasks = store.load()
    task = _find(tasks, args.id)
    if task is None:
        print(f"No task with id {args.id}", file=sys.stderr)
        return 1
    if task.done:
        print(f"Task {task.id} is already done", file=sys.stderr)
        return 1
    task.done = True
    if task.every:
        nd = dates.next_due(date.fromisoformat(task.due), task.every,
                            task.anchor or date.fromisoformat(task.due).day, dates.today())
        tasks.append(Task(id=_next_id(tasks), title=task.title, due=nd.isoformat(),
                          every=task.every, anchor=task.anchor))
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
    p_add.add_argument("--due")
    p_add.add_argument("--every")
    p_add.set_defaults(func=cmd_add)

    p_list = sub.add_parser("list", help="list tasks")
    p_list.add_argument("--all", action="store_true", help="include done tasks")
    p_list.add_argument("--overdue", action="store_true", help="only overdue tasks")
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
