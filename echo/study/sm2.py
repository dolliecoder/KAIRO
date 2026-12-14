"""The SM-2 spaced-repetition schedule (the algorithm behind SuperMemo 2 and Anki's classic mode).

A grade of 3 or more is a pass. A pass pushes the next review further out; a fail brings the card back
tomorrow and counts as a lapse."""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

from .models import Card, GRADES, CardError

MIN_EASE = 1.3
FIRST_INTERVAL = 1
SECOND_INTERVAL = 6


@dataclass(frozen=True)
class State:
    ease: float
    interval_days: int
    repetitions: int


def next_state(ease: float, interval_days: int, repetitions: int, grade: int) -> State:
    if grade not in GRADES:
        raise CardError(f"a grade is one of {GRADES}")
    if grade < 3:
        return State(ease=ease, interval_days=FIRST_INTERVAL, repetitions=0)
    repetitions += 1
    if repetitions == 1:
        interval_days = FIRST_INTERVAL
    elif repetitions == 2:
        interval_days = SECOND_INTERVAL
    else:
        interval_days = max(1, round(interval_days * ease))
    miss = 5 - grade
    ease = max(MIN_EASE, ease + 0.1 - miss * (0.08 + miss * 0.02))
    return State(ease=round(ease, 2), interval_days=interval_days, repetitions=repetitions)


def apply_review(card: Card, grade: int, today: dt.date) -> Card:
    """Move a card to its next state and due date. Returns the same card, changed in place."""
    was_learned = card.repetitions > 0
    state = next_state(card.ease, card.interval_days, card.repetitions, grade)
    if grade < 3 and was_learned:
        card.lapses += 1
    card.ease = state.ease
    card.interval_days = state.interval_days
    card.repetitions = state.repetitions
    card.due = today + dt.timedelta(days=state.interval_days)
    return card


def preview(card: Card, today: dt.date) -> dict[int, dt.date]:
    """When the card would next be due for each grade, without changing it."""
    out = {}
    for grade in GRADES:
        state = next_state(card.ease, card.interval_days, card.repetitions, grade)
        out[grade] = today + dt.timedelta(days=state.interval_days)
    return out
