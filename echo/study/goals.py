"""Daily goals: how much of today's target is done."""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from typing import Sequence

from .models import Review


@dataclass(frozen=True)
class Goal:
    daily_cards: int = 20
    daily_minutes: int = 10


def cards_done(reviews: Sequence[Review], day: dt.date) -> int:
    return sum(1 for r in reviews if r.day == day)


def minutes_done(reviews: Sequence[Review], day: dt.date) -> float:
    return sum(r.seconds for r in reviews if r.day == day) / 60


def progress(goal: Goal, reviews: Sequence[Review], day: dt.date) -> int:
    """Percent of the card goal reached today, capped at 100."""
    return min(100, cards_done(reviews, day) * 100 // goal.daily_cards)


def goal_met(goal: Goal, reviews: Sequence[Review], day: dt.date) -> bool:
    return cards_done(reviews, day) >= goal.daily_cards or minutes_done(reviews, day) >= goal.daily_minutes


def days_met(goal: Goal, reviews: Sequence[Review], days: Sequence[dt.date]) -> int:
    return sum(1 for d in days if goal_met(goal, reviews, d))


def remaining(goal: Goal, reviews: Sequence[Review], day: dt.date) -> int:
    return max(0, goal.daily_cards - cards_done(reviews, day))
