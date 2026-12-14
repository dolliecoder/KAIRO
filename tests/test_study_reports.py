"""The weekly report.
Run: python -m tests.test_study_reports"""
import datetime as dt

from echo.study import reports
from echo.study.models import Review

TODAY = dt.date(2026, 3, 16)
LAST_MON = dt.date(2026, 3, 9)
import sys
sys.stdout.reconfigure(encoding="utf-8")
failed = 0


def check(name, ok, detail=""):
    global failed
    failed += not ok
    print(("PASS " if ok else "FAIL ") + name + (f"   {detail}" if detail and not ok else ""))


week = [Review(i, 4 if i % 2 else 2, LAST_MON + dt.timedelta(days=i % 3), 6.0) for i in range(6)]
text = reports.weekly_report(week, TODAY)
check("the report names the card count", "६ कार्ड" in text, text)
check("the report gives the accuracy", "%" in text, text)
check("an empty week still reports", "० कार्ड" in reports.weekly_report([], TODAY))
check("hardest cards are listed", "कार्ड" in reports.hardest_report([Review(7, 0, TODAY), Review(7, 1, TODAY)]))
check("no hard cards says so", "मुश्किल नहीं" in reports.hardest_report([Review(7, 5, TODAY)]))

print("\nall passed" if not failed else f"\n{failed} FAILED")
sys.exit(1 if failed else 0)
