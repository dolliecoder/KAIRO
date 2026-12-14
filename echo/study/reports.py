"""The weekly study report KAIRO reads out on Monday morning."""
from __future__ import annotations

import datetime as dt
from typing import Sequence

from . import formatting as fmt
from . import stats, streaks
from .models import Review


def weekly_report(reviews: Sequence[Review], today: dt.date) -> str:
    monday, sunday = streaks.week_of(today - dt.timedelta(days=7))
    week = [r for r in reviews if monday <= r.day <= sunday]
    days = {r.day for r in reviews}
    lines = [f"पिछले हफ़्ते {fmt.plural_cards(len(week))} दोहराए।"]
    if week:
        lines.append(f"सही जवाब {fmt.format_percent(stats.accuracy(week))} रहे।")
        lines.append(f"औसतन हर कार्ड पर {fmt.format_duration(stats.average_seconds(week))} लगे।")
    lines.append(f"लगातार {fmt.to_hindi_digits(streaks.current_streak(days, today))} दिन से पढ़ रहे हो।")
    missed = streaks.missed_days(days, monday, sunday)
    if missed:
        lines.append(f"{fmt.to_hindi_digits(len(missed))} दिन छूट गए।")
    return " ".join(lines)


def hardest_report(reviews: Sequence[Review], top: int = 3) -> str:
    hard = stats.hardest_cards(reviews, top)
    if not hard:
        return "कोई कार्ड मुश्किल नहीं निकला।"
    parts = [f"कार्ड {fmt.to_hindi_digits(cid)} ({fmt.to_hindi_digits(n)} बार गलत)" for cid, n in hard]
    return "सबसे मुश्किल: " + ", ".join(parts)
