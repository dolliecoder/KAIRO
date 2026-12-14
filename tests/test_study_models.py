"""Study cards: what is accepted and what is refused.
Run: python -m tests.test_study_models"""
import datetime as dt

from echo.study.models import Card, CardError, Review
import sys
sys.stdout.reconfigure(encoding="utf-8")
failed = 0


def check(name, ok, detail=""):
    global failed
    failed += not ok
    print(("PASS " if ok else "FAIL ") + name + (f"   {detail}" if detail and not ok else ""))



def refused(card):
    try:
        card.validate()
        return False
    except CardError:
        return True


check("a normal card is accepted", not refused(Card("राजधानी?", "दिल्ली")))
check("the front and back are trimmed", Card("  a ", " b ").validate().front == "a")
check("an empty front is refused", refused(Card("", "b")))
check("an empty back is refused", refused(Card("a", "   ")))
check("a front over 400 characters is refused", refused(Card("x" * 401, "b")))
check("a back over 800 characters is refused", refused(Card("a", "y" * 801)))
check("a deck name with a quote is refused", refused(Card("a", "b", deck="it's")))
check("a Hindi deck name is accepted", not refused(Card("a", "b", deck="इतिहास")))
check("ease below 1.3 is refused", refused(Card("a", "b", ease=1.0)))
check("a new card is new", Card("a", "b").is_new)
check("a learned card is not new", not Card("a", "b", repetitions=2, interval_days=6).is_new)
c = Card("a", "b", deck="d", id=4, ease=2.1, interval_days=3, repetitions=2, lapses=1)
back = Card.from_row({**c.to_row(), "id": 4})
check("a card survives to_row and from_row", back == c, str(back))
try:
    Review(1, 9, dt.date(2026, 1, 1)).validate()
    check("a grade of 9 is refused", False)
except CardError:
    check("a grade of 9 is refused", True)
check("a good review is accepted", Review(1, 4, dt.date(2026, 1, 1), 3.5).validate().grade == 4)

print("\nall passed" if not failed else f"\n{failed} FAILED")
sys.exit(1 if failed else 0)
