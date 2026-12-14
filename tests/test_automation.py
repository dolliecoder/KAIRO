"""Voice automation. Run: python -m tests.test_automation"""
import sys

from echo import automation

failed = 0


def check(name, ok):
    global failed
    failed += not ok
    print(("PASS " if ok else "FAIL ") + name)


check("run a command", "hello" in automation.handle("run echo hello"))
check("maths", automation.handle("calculate 6*7") == "42")
check("plain sentences are not automation", automation.handle("kal ka plan batao") is None)

print("\nall passed" if not failed else f"\n{failed} FAILED")
sys.exit(1 if failed else 0)
