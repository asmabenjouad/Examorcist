"""Pure ghost/haunting logic — no DB access, no side effects."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


GHOST_DIFFICULTY_RANK = {
    "facile": 0,
    "moyen": 1,
    "difficile": 2,
    "cauchemar": 3,
}

GHOST_KINDS = {
    "facile": ("👻", "Spectre"),
    "moyen": ("👻", "Phantom"),
    "difficile": ("🧟", "Ghoul"),
    "cauchemar": ("💀", "Demon"),
}


@dataclass
class GhostState:
    task_id: int
    spot_id: int
    spot_name: str
    level: int          # 1–5
    difficulty: str = "moyen"


def ghost_kind(difficulty: str) -> tuple[str, str]:
    """Return the emoji and name for a task's ghost species."""
    return GHOST_KINDS.get(difficulty, GHOST_KINDS["moyen"])


def compute_ghost_level(
    missed: int,
    deadline: date,
    today: date,
    grace_minutes: int,
    difficulty: str = "moyen",
) -> int:
    """
    Ghost level depends on missed and overdue days, then task difficulty.

    overdue_days counts days after deadline beyond the grace period.
    grace_minutes is converted to fractional days (rounded down).
    """
    grace_days = grace_minutes // (60 * 24)
    overdue_days = max(0, (today - deadline).days - grace_days)
    retard = max(0, missed + overdue_days)
    if retard == 0:
        return 0

    if difficulty == "facile":
        level = (retard + 1) // 2
    elif difficulty == "difficile":
        level = retard + 1
    elif difficulty == "cauchemar":
        level = retard + 2
    else:
        level = retard
    return min(5, level)


def list_active_ghosts(
    tasks: list,          # list of TaskInput (avoid circular import)
    spots: dict[int, str],  # spot_id -> spot_name
    today: date,
    difficulty: str = "moyen",
) -> list[GhostState]:
    """Return one GhostState per task that has a ghost level >= 1."""
    ghosts: list[GhostState] = []
    for task in tasks:
        if task.done:
            continue
        if task.spot_id is None:
            continue
        task_difficulty = getattr(task, "difficulty", difficulty) or difficulty
        level = compute_ghost_level(
            task.missed, task.deadline, today, task.grace_minutes, task_difficulty
        )
        if level >= 1:
            spot_name = spots.get(task.spot_id, "?")
            ghosts.append(
                GhostState(
                    task_id=task.id,
                    spot_id=task.spot_id,
                    spot_name=spot_name,
                    level=level,
                    difficulty=task_difficulty,
                )
            )
    return ghosts


def summarize_spot_ghosts(
    ghost_states: list[GhostState],
) -> dict[int, tuple[int, str, str]]:
    """Return each spot's capped combined level and hardest task's species."""
    totals: dict[int, int] = {}
    hardest_by_spot: dict[int, GhostState] = {}
    for ghost in ghost_states:
        totals[ghost.spot_id] = min(5, totals.get(ghost.spot_id, 0) + ghost.level)
        hardest = hardest_by_spot.get(ghost.spot_id)
        if hardest is None or GHOST_DIFFICULTY_RANK.get(
            ghost.difficulty, 1
        ) > GHOST_DIFFICULTY_RANK.get(hardest.difficulty, 1):
            hardest_by_spot[ghost.spot_id] = ghost

    return {
        spot_id: (level, *ghost_kind(hardest_by_spot[spot_id].difficulty))
        for spot_id, level in totals.items()
    }
