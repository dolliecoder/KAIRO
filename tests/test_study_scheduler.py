"""Choosing what to study today.
Run: python -m tests.test_study_scheduler"""
import datetime as dt

from echo.study import scheduler
from echo.study.models import Card

TODAY = dt.date(2026, 3, 10)


def learned(i, deck, due_in):
    return Card(f"q{i}", f"a{i}", deck=deck, id=i, repetitions=2, interval_days=6, due=TODAY + dt.timedelta(days=due_in))
import sys
sys.stdout.reconfigure(encoding="utf-8")
failed = 0


def check(name, ok, detail=""):
    global failed
    failed += not ok
    print(("PASS " if ok else "FAIL ") + name + (f"   {detail}" if detail and not ok else ""))


cards = [learned(1, "a", -3), learned(2, "a", 0), learned(3, "a", 4), learned(4, "b", -1)]
due = scheduler.due_cards(cards, TODAY)
check("only cards that are due come back", {c.id for c in due} == {1, 2, 4}, str([c.id for c in due]))
check("the decks are mixed, not one after the other", [c.deck for c in due][:2] == ["a", "b"], str([c.deck for c in due]))
check("overdue_days counts days late", scheduler.overdue_days(cards[0], TODAY) == 3)
check("a card due in future is 0 days overdue", scheduler.overdue_days(cards[2], TODAY) == 0)

fresh = [Card(f"n{i}", "b", id=10 + i, created=TODAY) for i in range(30)]
due = scheduler.due_cards(fresh, TODAY, new_limit=5)
check("new cards are limited", 0 < len(due) < 30, str(len(due)))
due = scheduler.due_cards(cards + fresh, TODAY, total_limit=4)
check("the total limit holds", len(due) == 4, str(len(due)))
fc = scheduler.forecast(cards, TODAY, days=7)
check("forecast puts overdue cards on today", fc[TODAY] == 3, str(fc))
check("forecast covers the asked days", len(fc) == 7)

print("\nall passed" if not failed else f"\n{failed} FAILED")
sys.exit(1 if failed else 0)
