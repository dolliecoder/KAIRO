"""Reading cards in from a CSV or JSON file, for example one written by exporter.py."""
from __future__ import annotations

import csv
import json
import os

from .models import Card, CardError

IMPORT_DIR = os.path.join(os.path.expanduser("~"), "KAIRO", "imports")


def resolve(name: str) -> str:
    """A bare file name is looked for in the imports folder."""
    if os.path.isabs(name):
        return name
    return os.path.join(IMPORT_DIR, name)


def _cards(rows, errors: list[str]) -> list[Card]:
    out = []
    for i, row in enumerate(rows, start=1):
        try:
            out.append(Card.from_row(row).validate())
        except Exception:
            errors.append(f"row {i} was skipped")
    return out


def from_csv(name: str, errors: list[str] | None = None) -> list[Card]:
    errors = errors if errors is not None else []
    with open(resolve(name), newline="", encoding="utf-8") as f:
        return _cards(csv.DictReader(f), errors)


def from_json(name: str, errors: list[str] | None = None) -> list[Card]:
    errors = errors if errors is not None else []
    with open(resolve(name), encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise CardError("the file must hold a list of cards")
    return _cards(data, errors)


def from_tabs(text: str) -> list[Card]:
    """The front<TAB>back format that exporter.to_text writes."""
    cards = []
    for line in text.splitlines():
        if "\t" not in line:
            continue
        front, back = line.split("\t", 1)
        cards.append(Card(front=front, back=back).validate())
    return cards
