"""Pure ghost/haunting logic — no DB access, no side effects."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass
class GhostState:
    task_id: int
    spot_id: int
    spot_name: str
    level: int          # 1–5


def compute_ghost_level(
    missed: int,
    deadline: date,
    today: date,
    grace_minutes: int,
) -> int:
    """
    Ghost level = min(5, missed_days + overdue_days).

    overdue_days counts days after deadline beyond the grace period.
    grace_minutes is converted to fractional days (rounded down).
    """
    grace_days = grace_minutes // (60 * 24)
    overdue_days = max(0, (today - deadline).days - grace_days)
    level = missed + overdue_days
    return min(5, level)


def list_active_ghosts(
    tasks: list,          # list of TaskInput (avoid circular import)
    spots: dict[int, str],  # spot_id -> spot_name
    today: date,
) -> list[GhostState]:
    """Return one GhostState per task that has a ghost level >= 1."""
    ghosts: list[GhostState] = []
    for task in tasks:
        if task.done:
            continue
        if task.spot_id is None:
            continue
        level = compute_ghost_level(task.missed, task.deadline, today, task.grace_minutes)
        if level >= 1:
            spot_name = spots.get(task.spot_id, "?")
            ghosts.append(
                GhostState(
                    task_id=task.id,
                    spot_id=task.spot_id,
                    spot_name=spot_name,
                    level=level,
                )
            )
    return ghosts
