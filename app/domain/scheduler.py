"""Pure scheduling logic — no DB access, no side effects."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, time, timedelta
from typing import Optional


@dataclass
class TaskInput:
    id: int
    subject: str
    task_type: str
    deadline: date
    duration_hours: float
    spot_id: Optional[int]
    done: bool
    missed: int
    grace_minutes: int
    difficulty: str = "moyen"


@dataclass
class SpotInput:
    id: int
    name: str


@dataclass
class ScheduledTask:
    task_id: int
    subject: str
    task_type: str
    deadline: date
    duration_hours: float
    spot_id: int
    spot_name: str
    scheduled_date: date
    scheduled_time: time
    overdue_warning: bool   # scheduled after deadline
    missed: int


def schedule_tasks(
    tasks: list[TaskInput],
    spots: list[SpotInput],
    hours_per_day: float,
    today: date,
) -> list[ScheduledTask]:
    """
    Assign each pending task to a day+time slot starting from today.

    Rules:
    - Skip done tasks.
    - Sort by deadline asc, then duration desc.
    - Fill days starting at today, slots from 09:00.
    - 'spot_id=None' means auto: rotate through spots list.
    - Mark overdue_warning=True if scheduled_date > deadline.
    - Increment missed counter if scheduled_date < today (already past).
    """
    if not spots:
        return []

    pending = [t for t in tasks if not t.done]
    pending.sort(key=lambda t: (t.deadline, -t.duration_hours))

    spot_map = {s.id: s.name for s in spots}
    spot_ids = [s.id for s in spots]
    auto_index = 0

    result: list[ScheduledTask] = []
    current_day = today
    day_hours_used = 0.0
    slot_start_hour = 9

    for task in pending:
        # Assign spot
        if task.spot_id is not None and task.spot_id in spot_map:
            sid = task.spot_id
            sname = spot_map[sid]
        else:
            sid = spot_ids[auto_index % len(spot_ids)]
            sname = spot_map[sid]
            auto_index += 1

        # Effective daily capacity: at least as large as this task so the
        # loop below always terminates (a task longer than hours_per_day
        # gets its own day).
        effective_capacity = max(hours_per_day, task.duration_hours)

        # Find a day with enough room
        while day_hours_used + task.duration_hours > effective_capacity:
            current_day += timedelta(days=1)
            day_hours_used = 0.0

        # Compute slot time (capped so hour stays within 09:00–23:59)
        raw_hour = slot_start_hour + int(day_hours_used)
        minute = int((day_hours_used % 1) * 60)
        slot_time = time(hour=min(raw_hour, 23), minute=minute)

        missed = task.missed
        if current_day < today:
            missed += (today - current_day).days

        result.append(
            ScheduledTask(
                task_id=task.id,
                subject=task.subject,
                task_type=task.task_type,
                deadline=task.deadline,
                duration_hours=task.duration_hours,
                spot_id=sid,
                spot_name=sname,
                scheduled_date=current_day,
                scheduled_time=slot_time,
                overdue_warning=current_day > task.deadline,
                missed=missed,
            )
        )

        day_hours_used += task.duration_hours

    return result
