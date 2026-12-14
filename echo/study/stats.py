"""Numbers about how the study is going, worked out from the review log."""
from __future__ import annotations

import math
from collections import Counter
from typing import Sequence

from .models import Review

PASS_GRADE = 3


def accuracy(reviews: Sequence[Review]) -> float:
    """The share of reviews that were a pass, from 0 to 1."""
    passed = sum(1 for r in reviews if r.grade >= PASS_GRADE)
    return passed / len(reviews)


def grade_counts(reviews: Sequence[Review]) -> dict[int, int]:
    counts = Counter(r.grade for r in reviews)
    return {g: counts.get(g, 0) for g in range(6)}


def average_seconds(reviews: Sequence[Review]) -> float:
    timed = [r.seconds for r in reviews if r.seconds > 0]
    return sum(timed) / len(timed) if timed else 0.0


def percentile(values: Sequence[float], p: float) -> float:
    """Nearest-rank percentile, p from 0 to 100."""
    if not values:
        return 0.0
    ordered = sorted(values)
    rank = max(1, math.ceil(p / 100 * len(ordered)))
    return ordered[min(rank, len(ordered)) - 1]


def hardest_cards(reviews: Sequence[Review], top: int = 5) -> list[tuple[int, int]]:
    """Card ids with the most failed reviews, as (card_id, failures)."""
    fails = Counter(r.card_id for r in reviews if r.grade < PASS_GRADE)
    return fails.most_common(top)


def summary(reviews: Sequence[Review]) -> dict:
    times = [r.seconds for r in reviews if r.seconds > 0]
    return {
        "reviews": len(reviews),
        "accuracy": round(accuracy(reviews), 3),
        "average_seconds": round(average_seconds(reviews), 1),
        "median_seconds": percentile(times, 50),
        "slowest_seconds": percentile(times, 95),
        "grades": grade_counts(reviews),
    }
