"""Showing study numbers the way KAIRO speaks them: Hindi digits and Hindi durations."""
from __future__ import annotations

HINDI_DIGITS = str.maketrans("0123456789", "०१२३४५६७८९")


def to_hindi_digits(value) -> str:
    return str(value).translate(HINDI_DIGITS)


def format_duration(seconds: float) -> str:
    """90 -> '१ मिनट ३० सेकंड', 3700 -> '१ घंटा ६५ मिनट'."""
    seconds = int(round(seconds))
    if seconds < 60:
        return f"{to_hindi_digits(seconds)} सेकंड"
    minutes, secs = divmod(seconds, 60)
    if minutes < 60:
        text = f"{to_hindi_digits(minutes)} मिनट"
        return text + (f" {to_hindi_digits(secs)} सेकंड" if secs else "")
    hours = minutes // 60
    return f"{to_hindi_digits(hours)} घंटा {to_hindi_digits(minutes)} मिनट"


def format_percent(fraction: float) -> str:
    return to_hindi_digits(f"{round(fraction * 100)}") + "%"


def plural_cards(n: int) -> str:
    return f"{to_hindi_digits(n)} कार्ड"
