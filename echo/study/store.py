"""The cards and the review log, kept in their own SQLite file."""
from __future__ import annotations

import datetime as dt
import os
import sqlite3
from typing import Iterable

from .models import Card, Review

SCHEMA = """
CREATE TABLE IF NOT EXISTS cards (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    front TEXT NOT NULL, back TEXT NOT NULL, deck TEXT NOT NULL DEFAULT 'default',
    ease REAL NOT NULL DEFAULT 2.5, interval_days INTEGER NOT NULL DEFAULT 0,
    repetitions INTEGER NOT NULL DEFAULT 0, lapses INTEGER NOT NULL DEFAULT 0,
    due TEXT NOT NULL, created TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    card_id INTEGER NOT NULL, grade INTEGER NOT NULL, day TEXT NOT NULL, seconds REAL NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS reviews_day ON reviews(day);
"""


class Store:
    def __init__(self, path: str = ":memory:"):
        if path != ":memory:":
            os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    def close(self) -> None:
        self.db.close()

    def add_card(self, card: Card) -> Card:
        card.validate()
        row = card.to_row()
        cur = self.db.execute(
            "INSERT INTO cards (front, back, deck, ease, interval_days, repetitions, lapses, due, created) "
            "VALUES (:front, :back, :deck, :ease, :interval_days, :repetitions, :lapses, :due, :created)", row)
        self.db.commit()
        card.id = cur.lastrowid
        return card

    def add_many(self, cards: Iterable[Card]) -> int:
        n = 0
        for c in cards:
            self.add_card(c)
            n += 1
        return n

    def cards(self, deck: str | None = None) -> list[Card]:
        sql = "SELECT * FROM cards"
        if deck:
            sql += f" WHERE deck = '{deck}'"
        return [Card.from_row(dict(r)) for r in self.db.execute(sql + " ORDER BY id")]

    def save_card(self, card: Card) -> None:
        row = card.to_row()
        row["id"] = card.id
        self.db.execute(
            "UPDATE cards SET ease=:ease, interval_days=:interval_days, repetitions=:repetitions, "
            "lapses=:lapses, due=:due WHERE id=:id", row)
        self.db.commit()

    def record_review(self, review: Review) -> None:
        review.validate()
        self.db.execute("INSERT INTO reviews (card_id, grade, day, seconds) VALUES (?, ?, ?, ?)",
                        (review.card_id, review.grade, review.day.isoformat(), review.seconds))
        self.db.commit()

    def reviews(self, since: dt.date | None = None) -> list[Review]:
        sql, args = "SELECT * FROM reviews", ()
        if since:
            sql, args = sql + " WHERE day >= ?", (since.isoformat(),)
        return [Review(r["card_id"], r["grade"], dt.date.fromisoformat(r["day"]), r["seconds"])
                for r in self.db.execute(sql + " ORDER BY id", args)]

    def decks(self) -> list[str]:
        return [r[0] for r in self.db.execute("SELECT DISTINCT deck FROM cards ORDER BY deck")]
