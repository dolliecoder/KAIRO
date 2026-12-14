"""The study database.
Run: python -m tests.test_study_store"""
import datetime as dt

from echo.study.models import Card, CardError, Review
from echo.study.store import Store

D = dt.date(2026, 3, 10)
import sys
sys.stdout.reconfigure(encoding="utf-8")
failed = 0


def check(name, ok, detail=""):
    global failed
    failed += not ok
    print(("PASS " if ok else "FAIL ") + name + (f"   {detail}" if detail and not ok else ""))


s = Store()
a = s.add_card(Card("one", "1", deck="nums"))
b = s.add_card(Card("two", "2", deck="nums"))
c = s.add_card(Card("cat", "billi", deck="words"))
check("cards get ids", (a.id, b.id, c.id) == (1, 2, 3))
check("all cards come back in order", [x.front for x in s.cards()] == ["one", "two", "cat"])
check("a deck filter works", [x.front for x in s.cards("words")] == ["cat"])
check("decks are listed", s.decks() == ["nums", "words"])
try:
    s.add_card(Card("", "x"))
    check("an invalid card is refused", False)
except CardError:
    check("an invalid card is refused", True)

a.repetitions, a.interval_days, a.ease = 2, 6, 2.2
s.save_card(a)
back = s.cards("nums")[0]
check("save_card keeps the new state", (back.repetitions, back.interval_days, back.ease) == (2, 6, 2.2))

s.record_review(Review(1, 4, D, 5.0))
s.record_review(Review(2, 1, D + dt.timedelta(days=1), 9.0))
check("reviews are stored", len(s.reviews()) == 2)
check("reviews can be limited by date", len(s.reviews(since=D + dt.timedelta(days=1))) == 1)
try:
    s.record_review(Review(1, 8, D))
    check("a bad grade is refused", False)
except CardError:
    check("a bad grade is refused", True)
check("add_many counts the cards", Store().add_many([Card("x", "y"), Card("p", "q")]) == 2)
s.close()

print("\nall passed" if not failed else f"\n{failed} FAILED")
sys.exit(1 if failed else 0)
