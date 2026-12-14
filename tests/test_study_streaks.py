"""Study streaks.
Run: python -m tests.test_study_streaks"""
import datetime as dt

from echo.study import streaks

D = dt.date
TODAY = D(2026, 3, 10)
import sys
sys.stdout.reconfigure(encoding="utf-8")
failed = 0


def check(name, ok, detail=""):
    global failed
    failed += not ok
    print(("PASS " if ok else "FAIL ") + name + (f"   {detail}" if detail and not ok else ""))


days = [D(2026, 3, 10), D(2026, 3, 9), D(2026, 3, 8), D(2026, 3, 5)]
check("current streak counts back from today", streaks.current_streak(days, TODAY) == 3)
check("no reviews, no streak", streaks.current_streak([], TODAY) == 0)
check("longest streak finds the best run", streaks.longest_streak(days + [D(2026, 3, 1), D(2026, 3, 2)]) == 3)
check("longest streak of nothing is 0", streaks.longest_streak([]) == 0)
check("duplicate days count once", streaks.longest_streak([TODAY, TODAY, TODAY]) == 1)
check("a streak runs across a month end", streaks.longest_streak([D(2026, 2, 27), D(2026, 2, 28), D(2026, 3, 1)]) == 3)
check("missed days are listed", streaks.missed_days(days, D(2026, 3, 5), D(2026, 3, 10)) == [D(2026, 3, 6), D(2026, 3, 7)])
mon, sun = streaks.week_of(D(2026, 3, 11))
check("week_of gives Monday to Sunday", mon == D(2026, 3, 9) and sun == D(2026, 3, 15), f"{mon} {sun}")

print("\nall passed" if not failed else f"\n{failed} FAILED")
sys.exit(1 if failed else 0)
