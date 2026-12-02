"""Pure relic / journey quest logic."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Optional


@dataclass
class QuestDefinition:
    quest_type: str             # contemplation / photo / lecture
    label_fr: str
    description_fr: str
    duration_seconds: Optional[int]   # only for contemplation


@dataclass
class GraceResult:
    task_id: Optional[int]
    grace_added_minutes: int
    already_full: bool


# Catalogue — extend freely by appending QuestDefinition instances
QUEST_CATALOGUE: list[QuestDefinition] = [
    QuestDefinition(
        quest_type="contemplation",
        label_fr="Contemplation silencieuse",
        description_fr="5 minutes sans téléphone, les yeux ouverts sur le monde. Le bouton s'activera à la fin.",
        duration_seconds=300,
    ),
    QuestDefinition(
        quest_type="photo",
        label_fr="Chasse aux indices",
        description_fr="Prends en photo quelque chose de rouge, très ancien, un reflet ou une porte. La photo sert de preuve.",
        duration_seconds=None,
    ),
    QuestDefinition(
        quest_type="lecture",
        label_fr="Révision en chemin",
        description_fr="Relis une fiche ou tes notes pendant le trajet. Coche quand c'est fait.",
        duration_seconds=None,
    ),
]


def pick_quest(spot_id: int, seed: int) -> QuestDefinition:
    """Return a deterministic quest for a given spot + seed combination."""
    index = (spot_id * 31 + seed) % len(QUEST_CATALOGUE)
    return QUEST_CATALOGUE[index]


def apply_grace(
    tasks: list,        # list of TaskInput
    spot_id: int,
    today: date,
) -> GraceResult:
    """
    Add 30 grace minutes to the most urgent incomplete task at this spot
    that hasn't reached the 60-minute cap.

    Returns GraceResult indicating what happened.
    """
    eligible = [
        t for t in tasks
        if not t.done
        and t.spot_id == spot_id
        and t.grace_minutes < 60
    ]
    if not eligible:
        return GraceResult(task_id=None, grace_added_minutes=0, already_full=True)

    # Most urgent = earliest deadline, then shortest duration
    eligible.sort(key=lambda t: (t.deadline, t.duration_hours))
    target = eligible[0]

    added = min(30, 60 - target.grace_minutes)
    return GraceResult(task_id=target.id, grace_added_minutes=added, already_full=False)
