"""The SM-2 schedule.
Run: python -m tests.test_study_sm2"""
import datetime as dt

from echo.study import sm2
from echo.study.models import Card, CardError

TODAY = dt.date(2026, 3, 10)
import sys
sys.stdout.reconfigure(encoding="utf-8")
failed = 0


def check(name, ok, detail=""):
    global failed
    failed += not ok
    print(("PASS " if ok else "FAIL ") + name + (f"   {detail}" if detail and not ok else ""))


s = sm2.next_state(2.5, 0, 0, 4)
check("first pass -> 1 day", s.interval_days == 1 and s.repetitions == 1, str(s))
s = sm2.next_state(2.5, 1, 1, 4)
check("second pass -> 6 days", s.interval_days == 6 and s.repetitions == 2, str(s))
s = sm2.next_state(2.5, 6, 2, 4)
check("third pass -> interval times ease", s.interval_days == 15, str(s))
s = sm2.next_state(2.5, 15, 3, 2)
check("a fail resets to 1 day and no repetitions", s.interval_days == 1 and s.repetitions == 0, str(s))
check("a perfect grade raises the ease", sm2.next_state(2.5, 6, 2, 5).ease > 2.5)
check("a hard pass lowers the ease", sm2.next_state(2.5, 6, 2, 3).ease < 2.5)
low = 2.5
for _ in range(30):
    low = sm2.next_state(low, 6, 2, 3).ease
check("ease never drops below 1.3", low == 1.3, str(low))
try:
    sm2.next_state(2.5, 0, 0, 7)
    check("a grade of 7 is refused", False)
except CardError:
    check("a grade of 7 is refused", True)

c = Card("a", "b", id=1)
sm2.apply_review(c, 4, TODAY)
check("apply_review sets the due date", c.due == TODAY + dt.timedelta(days=1), str(c.due))
sm2.apply_review(c, 1, TODAY)
check("failing a learned-once card counts a lapse", c.lapses == 1 and c.repetitions == 0, str(c))
new = Card("x", "y", id=2)
sm2.apply_review(new, 0, TODAY)
check("failing a brand new card is not a lapse", new.lapses == 0)
p = sm2.preview(Card("a", "b"), TODAY)
check("preview gives a date for each of the six grades", len(p) == 6 and p[5] >= p[0])

print("\nall passed" if not failed else f"\n{failed} FAILED")
sys.exit(1 if failed else 0)
