"""Example AI-agent generated helper for AdaptOrch PR Diff Guard live demo."""

from __future__ import annotations


def calculate_proration_cents(monthly_cents: int, days_remaining: int, days_in_cycle: int = 30) -> int:
    if days_in_cycle <= 0:
        raise ValueError("days_in_cycle must be positive")
    clamped_days = max(0, min(days_remaining, days_in_cycle))
    return (monthly_cents * clamped_days) // days_in_cycle
