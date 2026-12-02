"""Demo fixture — pure data, no DB access."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Optional


@dataclass
class DemoSpot:
    name: str
    position_x: float
    position_y: float


@dataclass
class DemoTask:
    subject: str
    task_type: str
    deadline_offset_days: int   # relative to today
    duration_hours: float
    spot_index: int             # index into spots list
    done: bool = False
    missed: int = 0


@dataclass
class DemoData:
    spots: list[DemoSpot]
    tasks: list[DemoTask]
    xp: int
    souls: int


def get_demo_data(today: date) -> DemoData:
    """
    Returns a fixed demo dataset relative to 'today'.
    Includes one task already 2 days overdue at the library → ghost level 2.
    """
    spots = [
        DemoSpot(name="Bibliothèque",  position_x=0.2, position_y=0.3),
        DemoSpot(name="Café du coin",  position_x=0.75, position_y=0.25),
        DemoSpot(name="Salle B204",    position_x=0.5, position_y=0.75),
    ]

    tasks = [
        # Overdue task — was due 2 days ago → ghost level 2 at Bibliothèque
        DemoTask(
            subject="Maths",
            task_type="TD",
            deadline_offset_days=-2,
            duration_hours=2.0,
            spot_index=0,       # Bibliothèque
            missed=2,
        ),
        # Upcoming exam boss
        DemoTask(
            subject="Maths",
            task_type="Examen",
            deadline_offset_days=5,
            duration_hours=3.0,
            spot_index=0,
        ),
        DemoTask(
            subject="Physique",
            task_type="Révision",
            deadline_offset_days=3,
            duration_hours=1.5,
            spot_index=1,       # Café
        ),
        DemoTask(
            subject="Informatique",
            task_type="Projet",
            deadline_offset_days=7,
            duration_hours=4.0,
            spot_index=2,       # Salle B204
        ),
        DemoTask(
            subject="Physique",
            task_type="Devoir",
            deadline_offset_days=2,
            duration_hours=1.0,
            spot_index=1,
        ),
    ]

    return DemoData(spots=spots, tasks=tasks, xp=150, souls=150)
