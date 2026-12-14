"""Writing cards out, and reading them back in.
Run: python -m tests.test_study_exporter"""
import json
import os
import tempfile

from echo.study import exporter, loader
from echo.study.models import Card
import sys
sys.stdout.reconfigure(encoding="utf-8")
failed = 0


def check(name, ok, detail=""):
    global failed
    failed += not ok
    print(("PASS " if ok else "FAIL ") + name + (f"   {detail}" if detail and not ok else ""))


cards = [Card("capital of France", "Paris", deck="geo", id=1), Card("2 + 2", "4", deck="maths", id=2)]
tmp = tempfile.mkdtemp()
csv_path, json_path = os.path.join(tmp, "cards.csv"), os.path.join(tmp, "cards.json")

check("to_csv reports how many cards it wrote", exporter.to_csv(cards, csv_path) == 2)
check("to_json reports how many cards it wrote", exporter.to_json(cards, json_path) == 2)
with open(json_path, encoding="utf-8") as f:
    check("the JSON holds both cards", [c["front"] for c in json.load(f)] == ["capital of France", "2 + 2"])
check("to_text is front TAB back", exporter.to_text(cards).splitlines()[0] == "capital of France\tParis")

errors = []
back = loader.from_csv(csv_path, errors)
check("a CSV file reads back", [c.back for c in back] == ["Paris", "4"] and not errors, str(errors))
back = loader.from_json(json_path)
check("a JSON file reads back", [c.deck for c in back] == ["geo", "maths"])
check("the tab format reads back", [c.front for c in loader.from_tabs(exporter.to_text(cards))] == ["capital of France", "2 + 2"])
check("a line with no tab is skipped", loader.from_tabs("no tab here\na\tb")[0].front == "a")

bad = os.path.join(tmp, "bad.json")
with open(bad, "w", encoding="utf-8") as f:
    json.dump([{"front": "", "back": "x"}, {"front": "ok", "back": "fine"}], f)
errors = []
check("a bad row is skipped and noted", len(loader.from_json(bad, errors)) == 1 and len(errors) == 1, str(errors))
check("an absolute path is used as it is", loader.resolve(csv_path) == csv_path)
check("a bare name is looked up in the imports folder", loader.resolve("x.csv").endswith("x.csv") and "imports" in loader.resolve("x.csv"))

print("\nall passed" if not failed else f"\n{failed} FAILED")
sys.exit(1 if failed else 0)
