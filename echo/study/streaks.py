"""Study streaks: how many days in a row something was reviewed."""
from __future__ import annotations

import datetime as dt
from typing import Iterable

ONE_DAY = dt.timedelta(days=1)


def current_streak(days: Iterable[dt.date], today: dt.date) -> int:
    seen = set(days)
    streak = 0
    day = today
    while day in seen:
        streak += 1
        day -= ONE_DAY
    return streak


def longest_streak(days: Iterable[dt.date]) -> int:
    ordered = sorted(set(days))
    best = run = 0
    previous = None
    for d in ordered:
        run = run + 1 if previous is not None and d - previous == ONE_DAY else 1
        best = max(best, run)
        previous = d
    return best


def missed_days(days: Iterable[dt.date], start: dt.date, end: dt.date) -> list[dt.date]:
    """The days from start to end (both included) with no review."""
    seen = set(days)
    out = []
    day = start
    while day <= end:
        if day not in seen:
            out.append(day)
        day += ONE_DAY
    return out


def week_of(day: dt.date) -> tuple[dt.date, dt.date]:
    """Monday to Sunday of the week that holds the day."""
    monday = day - dt.timedelta(days=day.weekday())
    return monday, monday + dt.timedelta(days=6)
