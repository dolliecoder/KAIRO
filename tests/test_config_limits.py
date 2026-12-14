"""Whole-number settings read from the environment, and the quiz length that uses one. No network, no database.
Run: python -m tests.test_config_limits"""
import importlib
import os
import sys

from echo import config

sys.stdout.reconfigure(encoding="utf-8")
failed = 0


def check(name, ok, detail=""):
    global failed
    failed += not ok
    print(("PASS " if ok else "FAIL ") + name + (f"   {detail}" if detail and not ok else ""))


s = config.int_setting
check("a normal value is used", s("5", 3, 1, 10) == 5)
check("spaces around it are fine", s(" 7 ", 3, 1, 10) == 7)
check("missing gives the default", s(None, 3, 1, 10) == 3)
check("empty gives the default", s("", 3, 1, 10) == 3)
check("text gives the default, not a crash", s("many", 3, 1, 10) == 3)
check("a decimal gives the default", s("2.5", 3, 1, 10) == 3)
check("too small is raised to the lowest", s("0", 3, 1, 10) == 1)
check("negative is raised to the lowest", s("-4", 3, 1, 10) == 1)
check("too large is cut to the highest", s("500", 3, 1, 10) == 10)
check("the limits themselves are allowed", s("1", 3, 1, 10) == 1 and s("10", 3, 1, 10) == 10)


def quiz_length_with(value):
    """The setting as the app reads it at start-up, with QUIZ_QUESTIONS set to `value` (None: not set)."""
    old = os.environ.get("QUIZ_QUESTIONS")
    try:
        if value is None:
            os.environ.pop("QUIZ_QUESTIONS", None)
        else:
            os.environ["QUIZ_QUESTIONS"] = value
        return importlib.reload(config).QUIZ_QUESTIONS
    finally:
        if old is None:
            os.environ.pop("QUIZ_QUESTIONS", None)
        else:
            os.environ["QUIZ_QUESTIONS"] = old
        importlib.reload(config)


check("the quiz asks three questions by default", quiz_length_with(None) == 3)
check("QUIZ_QUESTIONS=6 makes it six", quiz_length_with("6") == 6)
check("QUIZ_QUESTIONS=99 is held to ten", quiz_length_with("99") == 10)
check("QUIZ_QUESTIONS=abc falls back to three", quiz_length_with("abc") == 3)

print("\nall passed" if not failed else f"\n{failed} FAILED")
sys.exit(1 if failed else 0)
