"""make_quiz keeps only questions that are real text. Uses a fake Gemini (no network).
Run: python -m tests.test_make_quiz"""
import sys

from echo import llm

sys.stdout.reconfigure(encoding="utf-8")
failed = 0


def check(name, ok, detail=""):
    global failed
    failed += not ok
    print(("PASS " if ok else "FAIL ") + name + (f"   {detail}" if detail and not ok else ""))


def make(items):
    """What make_quiz returns when Gemini answers with `items`."""
    llm.generate = lambda prompt, system, **kw: {"items": items}
    return llm.make_quiz(["नोट"])


good = {"question": "  प्रश्न?  ", "answer": " उत्तर "}
check("a normal item is kept and trimmed", make([good]) == [{"question": "प्रश्न?", "answer": "उत्तर"}])
check("an item whose question is a number is dropped, not a crash", make([{"question": 5, "answer": "उत्तर"}, good]) == [{"question": "प्रश्न?", "answer": "उत्तर"}])
check("an item whose answer is a list is dropped", make([{"question": "प्रश्न?", "answer": ["a"]}]) == [])
check("a blank question is dropped, not spoken as silence", make([{"question": "   ", "answer": "उत्तर"}]) == [])
check("a blank answer is dropped", make([{"question": "प्रश्न?", "answer": " "}]) == [])
check("a missing key is dropped", make([{"question": "प्रश्न?"}]) == [])
check("an item that is not an object is dropped", make(["text", None, 3, good]) == [{"question": "प्रश्न?", "answer": "उत्तर"}])
check("no items at all gives an empty quiz", make([]) == [])

print("\nall passed" if not failed else f"\n{failed} FAILED")
sys.exit(1 if failed else 0)
