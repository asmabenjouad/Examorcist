"""Pure game logic — XP, souls, levels, bosses, purchases."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional

STAGE_NAMES = ["Petite lueur", "Fantôme", "Spectre", "Banshee", "Roi des ombres"]
EXORCISM_XP_MULTIPLIERS = {
    "facile": 0.5,
    "moyen": 1,
    "difficile": 1.5,
    "cauchemar": 2,
}


@dataclass
class XPResult:
    xp_earned: int
    souls_earned: int
    exorcism_bonus: bool
    new_level: int
    new_stage: int
    stage_name: str


@dataclass
class BossState:
    subject: str
    total_hours: float
    remaining_hours: float
    defeated: bool


def calculate_xp(
    duration_hours: float,
    on_site: bool,
    before_deadline: bool,
    exorcism: bool,
    difficulty: str = "moyen",
) -> int:
    """
    XP formula:
      20 base
      + 10 * duration_hours
      + 10 if on_site
      + 10 if before_deadline
      + ceil(15 × difficulty multiplier) if exorcism bonus:
        facile 0.5, moyen 1, difficile 1.5, cauchemar 2
    """
    xp = 20 + int(10 * duration_hours)
    if on_site:
        xp += 10
    if before_deadline:
        xp += 10
    if exorcism:
        multiplier = EXORCISM_XP_MULTIPLIERS.get(difficulty, 1)
        xp += math.ceil(15 * multiplier)
    return xp


def compute_level(xp: int) -> int:
    return 1 + xp // 100


def compute_stage(level: int) -> int:
    return min(5, max(1, level))


def get_stage_name(stage: int) -> str:
    return STAGE_NAMES[stage - 1]


def build_xp_result(
    current_xp: int,
    duration_hours: float,
    on_site: bool,
    before_deadline: bool,
    exorcism: bool,
    difficulty: str = "moyen",
) -> XPResult:
    earned = calculate_xp(
        duration_hours, on_site, before_deadline, exorcism, difficulty
    )
    new_xp = current_xp + earned
    level = compute_level(new_xp)
    stage = compute_stage(level)
    return XPResult(
        xp_earned=earned,
        souls_earned=earned,
        exorcism_bonus=exorcism,
        new_level=level,
        new_stage=stage,
        stage_name=get_stage_name(stage),
    )


def compute_boss_states(tasks: list) -> list[BossState]:
    """
    One boss per subject that has at least one task of type 'Examen'.
    Boss HP = total hours of all tasks in that subject.
    Remaining HP = hours of non-done tasks.
    """
    exam_subjects: set[str] = {
        t.subject for t in tasks if t.task_type == "Examen"
    }
    bosses: dict[str, BossState] = {}
    for subject in exam_subjects:
        subject_tasks = [t for t in tasks if t.subject == subject]
        total = sum(t.duration_hours for t in subject_tasks)
        remaining = sum(t.duration_hours for t in subject_tasks if not t.done)
        bosses[subject] = BossState(
            subject=subject,
            total_hours=total,
            remaining_hours=remaining,
            defeated=(remaining == 0),
        )
    return list(bosses.values())


def apply_purchase(souls: int, item_cost: int) -> int:
    """Return remaining souls after purchase. Raises ValueError if insufficient."""
    if souls < item_cost:
        raise ValueError(f"Insufficient souls: have {souls}, need {item_cost}")
    return souls - item_cost
