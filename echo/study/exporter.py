"""Writing cards out so they can be backed up or opened in a spreadsheet."""
from __future__ import annotations

import csv
import json
from typing import Sequence

from .models import Card

FIELDS = ["front", "back", "deck", "ease", "interval_days", "repetitions", "lapses", "due", "created"]


def to_csv(cards: Sequence[Card], path: str) -> int:
    with open(path, "w") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for card in cards:
            writer.writerow(card.to_row())
    return len(cards)


def to_json(cards: Sequence[Card], path: str) -> int:
    with open(path, "w", encoding="utf-8") as f:
        json.dump([c.to_row() for c in cards], f, ensure_ascii=False, indent=2)
    return len(cards)


def to_text(cards: Sequence[Card]) -> str:
    """One card per line, front then back, split by a tab: the format most flashcard apps import."""
    return "\n".join(f"{c.front}\t{c.back}" for c in cards)
