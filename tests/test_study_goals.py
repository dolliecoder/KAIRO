"""Daily goals.
Run: python -m tests.test_study_goals"""
import datetime as dt

from echo.study import goals
from echo.study.models import Review

D = dt.date(2026, 3, 10)
G = goals.Goal(daily_cards=4, daily_minutes=1)


def day(n, secs=5.0):
    return [Review(i, 4, D, secs) for i in range(n)]
import sys
sys.stdout.reconfigure(encoding="utf-8")
failed = 0


def check(name, ok, detail=""):
    global failed
    failed += not ok
    print(("PASS " if ok else "FAIL ") + name + (f"   {detail}" if detail and not ok else ""))


check("cards_done counts only that day", goals.cards_done(day(3) + [Review(9, 4, D - dt.timedelta(days=1))], D) == 3)
check("minutes_done sums the seconds", goals.minutes_done(day(6, 10.0), D) == 1.0)
check("progress is a percent", goals.progress(G, day(2), D) == 50)
check("progress is capped at 100", goals.progress(G, day(9), D) == 100)
check("goal met by cards", goals.goal_met(G, day(4, 1.0), D))
check("goal met by minutes", goals.goal_met(G, day(2, 40.0), D))
check("goal not met", not goals.goal_met(G, day(1, 1.0), D))
check("remaining never goes negative", goals.remaining(G, day(9), D) == 0 and goals.remaining(G, day(1), D) == 3)
check("days_met counts the good days", goals.days_met(G, day(4), [D, D - dt.timedelta(days=1)]) == 1)

print("\nall passed" if not failed else f"\n{failed} FAILED")
sys.exit(1 if failed else 0)
