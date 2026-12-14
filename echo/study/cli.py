"""A small command line for study mode: python -m echo.study.cli add|due|review|stats|export|import."""
from __future__ import annotations

import argparse
import datetime as dt
import os
import sys

from . import exporter, loader, reports, scheduler, sm2, stats
from .models import Card, Review
from .store import Store

DEFAULT_DB = os.path.join(os.path.expanduser("~"), "KAIRO", "study.db")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="study")
    p.add_argument("--db", default=DEFAULT_DB)
    sub = p.add_subparsers(dest="command", required=True)
    add = sub.add_parser("add")
    add.add_argument("front")
    add.add_argument("back")
    add.add_argument("--deck", default="default")
    sub.add_parser("due")
    rev = sub.add_parser("review")
    rev.add_argument("card_id", type=int)
    rev.add_argument("grade", type=int)
    rev.add_argument("--seconds", type=float, default=0.0)
    sub.add_parser("stats")
    sub.add_parser("report")
    exp = sub.add_parser("export")
    exp.add_argument("path")
    exp.add_argument("--format", choices=["csv", "json"], default="json")
    imp = sub.add_parser("import")
    imp.add_argument("name")
    return p


def main(argv: list[str] | None = None, today: dt.date | None = None, out=None) -> int:
    out = out or sys.stdout
    today = today or dt.date.today()
    args = build_parser().parse_args(argv)
    store = Store(args.db)
    try:
        if args.command == "add":
            card = store.add_card(Card(args.front, args.back, args.deck))
            print(f"added card {card.id}", file=out)
        elif args.command == "due":
            for c in scheduler.due_cards(store.cards(), today):
                print(f"{c.id}\t{c.deck}\t{c.front}", file=out)
        elif args.command == "review":
            card = next((c for c in store.cards() if c.id == args.card_id), None)
            if card is None:
                print("no such card", file=out)
                return 1
            sm2.apply_review(card, args.grade, today)
            store.save_card(card)
            store.record_review(Review(card.id, args.grade, today, args.seconds))
            print(f"next review on {card.due.isoformat()}", file=out)
        elif args.command == "stats":
            print(stats.summary(store.reviews()), file=out)
        elif args.command == "report":
            print(reports.weekly_report(store.reviews(), today), file=out)
        elif args.command == "export":
            write = exporter.to_csv if args.format == "csv" else exporter.to_json
            print(f"wrote {write(store.cards(), args.path)} cards", file=out)
        elif args.command == "import":
            cards = loader.from_json(args.name) if args.name.endswith(".json") else loader.from_csv(args.name)
            print(f"imported {store.add_many(cards)} cards", file=out)
    finally:
        store.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
