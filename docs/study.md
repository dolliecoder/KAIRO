# Study mode

Study mode turns the notes KAIRO remembers into flashcards and asks for them again just before they would be forgotten. It uses the SM-2 schedule, the same idea as Anki's classic mode.

Everything lives in `echo/study/`. It needs nothing beyond Python's standard library, and it keeps its cards in its own SQLite file (`~/KAIRO/study.db` by default), so a mistake here can never damage the notes database.

## How a review works

1. KAIRO picks the cards that are due today (`scheduler.due_cards`). Overdue cards come first, decks are mixed so one long deck does not crowd out the others, and only a limited number of new cards are added each day (10 by default). The whole day is capped at 50 cards.
2. You see the front, answer, then say how it went on a scale from 0 to 5:

   | Grade | Meaning |
   |---|---|
   | 0 | no idea at all |
   | 1 | wrong, but the answer felt familiar |
   | 2 | wrong, but it was easy to recall once shown |
   | 3 | right, with real effort |
   | 4 | right, after a short hesitation |
   | 5 | right, instantly |

3. A grade of 3 or more is a pass. The first pass schedules the card for tomorrow, the second for 6 days later, and after that the gap grows by the card's ease factor (2.5 to start, never below 1.3). A fail brings the card back tomorrow and counts as a lapse.

## The command line

```
python -m echo.study.cli add "capital of Japan" "Tokyo" --deck geo
python -m echo.study.cli due
python -m echo.study.cli review 1 5 --seconds 4
python -m echo.study.cli stats
python -m echo.study.cli report
python -m echo.study.cli export cards.json --format json
python -m echo.study.cli import cards.json
```

`--db PATH` points any command at a different database. `import` looks for a bare file name in `~/KAIRO/imports`.

## What each module does

| Module | Job |
|---|---|
| `models.py` | `Card` and `Review`, and the checks that keep bad input out |
| `sm2.py` | the schedule: next interval and ease for a grade |
| `scheduler.py` | which cards to show today, and a seven day forecast |
| `streaks.py` | current and longest streak, missed days, the week of a date |
| `stats.py` | accuracy, grade counts, timing percentiles, the hardest cards |
| `goals.py` | a daily target in cards or minutes and how much of it is done |
| `formatting.py` | Hindi digits and spoken durations |
| `reports.py` | the weekly report KAIRO reads out |
| `exporter.py` | CSV, JSON and tab-separated output |
| `loader.py` | reading cards back in |
| `store.py` | the SQLite storage |
| `cli.py` | the command line above |

## Limits

- A card front is at most 400 characters and a back at most 800.
- A deck name is 1 to 40 letters, digits, spaces, dashes or underscores. Hindi names are fine.
- Nothing in study mode uses the network or the microphone; speaking the cards aloud is a later step.

## Running the tests

Each module has its own test file, run the same way as the rest of KAIRO's tests:

```
python -m tests.test_study_models
python -m tests.test_study_sm2
python -m tests.test_study_scheduler
python -m tests.test_study_streaks
python -m tests.test_study_stats
python -m tests.test_study_goals
python -m tests.test_study_formatting
python -m tests.test_study_reports
python -m tests.test_study_exporter
python -m tests.test_study_store
python -m tests.test_study_cli
```
