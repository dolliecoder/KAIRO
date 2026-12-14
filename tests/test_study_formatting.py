"""Hindi digits and durations.
Run: python -m tests.test_study_formatting"""
from echo.study import formatting as f
import sys
sys.stdout.reconfigure(encoding="utf-8")
failed = 0


def check(name, ok, detail=""):
    global failed
    failed += not ok
    print(("PASS " if ok else "FAIL ") + name + (f"   {detail}" if detail and not ok else ""))


check("digits become Hindi digits", f.to_hindi_digits(2026) == "२०२६")
check("text without digits is unchanged", f.to_hindi_digits("abc") == "abc")
check("seconds only", f.format_duration(45) == "४५ सेकंड", f.format_duration(45))
check("minutes and seconds", f.format_duration(90) == "१ मिनट ३० सेकंड", f.format_duration(90))
check("whole minutes drop the seconds", f.format_duration(120) == "२ मिनट", f.format_duration(120))
check("percent", f.format_percent(0.756) == "७६%", f.format_percent(0.756))
check("cards", f.plural_cards(12) == "१२ कार्ड")

print("\nall passed" if not failed else f"\n{failed} FAILED")
sys.exit(1 if failed else 0)
