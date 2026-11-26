"""Date helpers: today, parsing, repeat series."""
import calendar
import os
import re
from datetime import date, timedelta

ISO = re.compile(r"\d{4}-\d{2}-\d{2}")


def today() -> date:
    env = os.environ.get("TINYTODO_TODAY")
    return date.fromisoformat(env) if env else date.today()


def parse_due(text: str) -> date:
    if text == "today":
        return today()
    if text == "tomorrow":
        return today() + timedelta(days=1)
    if not ISO.fullmatch(text):
        raise ValueError
    return date.fromisoformat(text)


def add_months(d: date, n: int, anchor: int) -> date:
    m = d.month - 1 + n
    y, m = d.year + m // 12, m % 12 + 1
    return date(y, m, min(anchor, calendar.monthrange(y, m)[1]))


def next_due(due: date, every: str, anchor: int, now: date) -> date:
    floor = max(due, now)
    d = due
    while d <= floor:
        if every == "daily":
            d += timedelta(days=1)
        elif every == "weekly":
            d += timedelta(weeks=1)
        else:
            d = add_months(d, 1, anchor)
    return d
