"""The data study mode works on: cards, reviews and the checks that keep bad input out of the store."""
from __future__ import annotations

import datetime as dt
import unicodedata
from dataclasses import dataclass, field

MAX_FRONT = 400
MAX_BACK = 800
GRADES = (0, 1, 2, 3, 4, 5)


def valid_deck_name(name: str) -> bool:
    """1 to 40 letters, digits, spaces, dashes or underscores. Hindi vowel signs are combining marks, which a plain
    letter test refuses, so marks are allowed too."""
    if not 1 <= len(name) <= 40:
        return False
    return all(ch.isalnum() or ch in " -_" or unicodedata.category(ch).startswith("M") for ch in name)


class CardError(ValueError):
    """A card or a review that cannot be stored."""


@dataclass
class Card:
    front: str
    back: str
    deck: str = "default"
    id: int | None = None
    ease: float = 2.5
    interval_days: int = 0
    repetitions: int = 0
    lapses: int = 0
    due: dt.date = field(default_factory=dt.date.today)
    created: dt.date = field(default_factory=dt.date.today)

    @property
    def is_new(self) -> bool:
        return self.repetitions == 0 and self.interval_days == 0

    def validate(self) -> "Card":
        self.front = (self.front or "").strip()
        self.back = (self.back or "").strip()
        self.deck = (self.deck or "").strip()
        if not self.front or not self.back:
            raise CardError("a card needs both a front and a back")
        if len(self.front) > MAX_FRONT:
            raise CardError(f"the front is longer than {MAX_FRONT} characters")
        if len(self.back) > MAX_BACK:
            raise CardError(f"the back is longer than {MAX_BACK} characters")
        if not valid_deck_name(self.deck):
            raise CardError("a deck name is 1 to 40 letters, digits, spaces or dashes")
        if self.ease < 1.3:
            raise CardError("ease cannot be below 1.3")
        return self

    def to_row(self) -> dict:
        return {
            "front": self.front,
            "back": self.back,
            "deck": self.deck,
            "ease": self.ease,
            "interval_days": self.interval_days,
            "repetitions": self.repetitions,
            "lapses": self.lapses,
            "due": self.due.isoformat(),
            "created": self.created.isoformat(),
        }

    @classmethod
    def from_row(cls, row: dict) -> "Card":
        return cls(
            id=row.get("id"),
            front=row["front"],
            back=row["back"],
            deck=row.get("deck", "default"),
            ease=float(row.get("ease", 2.5)),
            interval_days=int(row.get("interval_days", 0)),
            repetitions=int(row.get("repetitions", 0)),
            lapses=int(row.get("lapses", 0)),
            due=dt.date.fromisoformat(row["due"]) if row.get("due") else dt.date.today(),
            created=dt.date.fromisoformat(row["created"]) if row.get("created") else dt.date.today(),
        )


@dataclass
class Review:
    card_id: int
    grade: int
    day: dt.date
    seconds: float = 0.0

    def validate(self) -> "Review":
        if self.grade not in GRADES:
            raise CardError(f"a grade is one of {GRADES}")
        if self.seconds < 0:
            raise CardError("seconds cannot be negative")
        return self
