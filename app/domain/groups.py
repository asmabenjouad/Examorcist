"""Pure group / collective challenge logic."""

from __future__ import annotations

import random
import string
from dataclasses import dataclass


@dataclass
class MemberInput:
    user_id: int
    pseudo: str
    hours_this_week: float


def generate_group_code() -> str:
    """Return a random 6-character alphanumeric code (uppercase)."""
    chars = string.ascii_uppercase + string.digits
    return "".join(random.choices(chars, k=6))


def compute_weekly_progress(members: list[MemberInput], goal_hours: float) -> float:
    """Return progress as a float between 0.0 and 1.0."""
    if goal_hours <= 0:
        return 1.0
    total = sum(m.hours_this_week for m in members)
    return min(1.0, total / goal_hours)


def rank_members(members: list[MemberInput]) -> list[MemberInput]:
    """Return members sorted by hours_this_week descending."""
    return sorted(members, key=lambda m: m.hours_this_week, reverse=True)
