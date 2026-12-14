"""Study statistics.
Run: python -m tests.test_study_stats"""
import datetime as dt

from echo.study import stats
from echo.study.models import Review

D = dt.date(2026, 3, 10)


def rv(card, grade, secs=0.0):
    return Review(card, grade, D, secs)
import sys
sys.stdout.reconfigure(encoding="utf-8")
failed = 0


def check(name, ok, detail=""):
    global failed
    failed += not ok
    print(("PASS " if ok else "FAIL ") + name + (f"   {detail}" if detail and not ok else ""))


rs = [rv(1, 5, 4), rv(1, 4, 6), rv(2, 2, 10), rv(3, 0, 12)]
check("accuracy is the share of passes", stats.accuracy(rs) == 0.5)
check("grade_counts has all six grades", stats.grade_counts(rs) == {0: 1, 1: 0, 2: 1, 3: 0, 4: 1, 5: 1})
check("average_seconds ignores untimed reviews", stats.average_seconds(rs + [rv(9, 5, 0)]) == 8.0)
check("average_seconds of nothing is 0", stats.average_seconds([]) == 0.0)
check("percentile 50 of four values", stats.percentile([4, 6, 10, 12], 50) == 6)
check("percentile 100 is the largest", stats.percentile([4, 6, 10, 12], 100) == 12)
check("percentile of nothing is 0", stats.percentile([], 50) == 0.0)
check("hardest cards counts only failures", stats.hardest_cards(rs + [rv(2, 1)]) == [(2, 2), (3, 1)], str(stats.hardest_cards(rs + [rv(2, 1)])))
s = stats.summary(rs)
check("summary carries the review count", s["reviews"] == 4 and s["accuracy"] == 0.5, str(s))

print("\nall passed" if not failed else f"\n{failed} FAILED")
sys.exit(1 if failed else 0)
