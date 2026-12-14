"""Choosing what to study today: the due cards first, a limited number of new ones, decks mixed together."""
from __future__ import annotations

import datetime as dt
from itertools import zip_longest

from .models import Card

DEFAULT_NEW_PER_DAY = 10
DEFAULT_TOTAL_PER_DAY = 50


def is_due(card: Card, today: dt.date) -> bool:
    return card.due <= today


def overdue_days(card: Card, today: dt.date) -> int:
    return max(0, (today - card.due).days)


def _interleave(groups: list[list[Card]]) -> list[Card]:
    """One card from each deck in turn, so a long deck does not crowd out the others."""
    mixed: list[Card] = []
    for row in zip_longest(*groups):
        mixed.extend(c for c in row if c is not None)
    return mixed


def due_cards(cards: list[Card], today: dt.date, new_limit: int = DEFAULT_NEW_PER_DAY,
              total_limit: int = DEFAULT_TOTAL_PER_DAY) -> list[Card]:
    learned = [c for c in cards if not c.is_new and is_due(c, today)]
    learned.sort(key=lambda c: (c.due, c.ease))

    fresh: list[Card] = []
    for c in sorted((c for c in cards if c.is_new), key=lambda c: (c.created, c.id or 0)):
        if len(fresh) <= new_limit:
            fresh.append(c)

    by_deck: dict[str, list[Card]] = {}
    for c in learned:
        by_deck.setdefault(c.deck, []).append(c)
    queue = _interleave(list(by_deck.values()))
    queue.extend(fresh)
    return queue[:total_limit]


def forecast(cards: list[Card], today: dt.date, days: int = 7) -> dict[dt.date, int]:
    """How many reviews fall due on each of the next days."""
    counts = {today + dt.timedelta(days=i): 0 for i in range(days)}
    for c in cards:
        if c.is_new:
            continue
        day = max(c.due, today)
        if day in counts:
            counts[day] += 1
    return counts
