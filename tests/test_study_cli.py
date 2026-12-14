"""The study command line.
Run: python -m tests.test_study_cli"""
import datetime as dt
import io
import os
import tempfile

from echo.study import cli

D = dt.date(2026, 3, 10)
db = os.path.join(tempfile.mkdtemp(), "study.db")


def run(*argv, today=D):
    out = io.StringIO()
    code = cli.main(["--db", db, *argv], today=today, out=out)
    return code, out.getvalue()
import sys
sys.stdout.reconfigure(encoding="utf-8")
failed = 0


def check(name, ok, detail=""):
    global failed
    failed += not ok
    print(("PASS " if ok else "FAIL ") + name + (f"   {detail}" if detail and not ok else ""))


code, text = run("add", "capital of Japan", "Tokyo", "--deck", "geo")
check("add reports the card id", code == 0 and "added card 1" in text, text)
run("add", "2 + 2", "4")
code, text = run("due")
check("new cards are listed as due", "capital of Japan" in text and "2 + 2" in text, text)
code, text = run("review", "1", "5", "--seconds", "4")
check("review says when the card is next due", "next review on 2026-03-11" in text, text)
code, text = run("review", "99", "4")
check("an unknown card is reported", code == 1 and "no such card" in text, text)
code, text = run("stats")
check("stats show one review", "'reviews': 1" in text, text)
code, text = run("report", today=D + dt.timedelta(days=7))
check("the weekly report is printed", "कार्ड" in text, text)
out_path = os.path.join(tempfile.mkdtemp(), "out.json")
code, text = run("export", out_path)
check("export writes the cards", code == 0 and "wrote 2 cards" in text and os.path.exists(out_path), text)
code, text = run("due", today=D + dt.timedelta(days=1))
check("the reviewed card is not due again the same day", "capital of Japan" not in run("due")[1])

print("\nall passed" if not failed else f"\n{failed} FAILED")
sys.exit(1 if failed else 0)
