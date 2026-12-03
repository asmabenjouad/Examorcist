"""Tests for app/domain/scheduler.py"""

from datetime import date, time, timedelta

import pytest

from app.domain.scheduler import ScheduledTask, SpotInput, TaskInput, schedule_tasks
from tests.conftest import d


# Anchor: 2024-10-01
TODAY = d(0)


def make_task(id: int, deadline_offset: int, duration: float, spot_id=1) -> TaskInput:
    return TaskInput(
        id=id,
        subject=f"Sujet{id}",
        task_type="TD",
        deadline=d(deadline_offset),
        duration_hours=duration,
        spot_id=spot_id,
        done=False,
        missed=0,
        grace_minutes=0,
    )


SPOTS = [SpotInput(id=1, name="Bibli"), SpotInput(id=2, name="Café")]


def test_empty_tasks():
    result = schedule_tasks([], SPOTS, 4.0, TODAY)
    assert result == []


def test_empty_spots():
    tasks = [make_task(1, 3, 2.0)]
    result = schedule_tasks(tasks, [], 4.0, TODAY)
    assert result == []


def test_single_task_starts_today():
    tasks = [make_task(1, 5, 2.0)]
    result = schedule_tasks(tasks, SPOTS, 4.0, TODAY)
    assert len(result) == 1
    assert result[0].scheduled_date == TODAY
    assert result[0].scheduled_time == time(9, 0)


def test_sort_by_deadline_then_duration():
    tasks = [
        make_task(1, 5, 1.0),   # later deadline
        make_task(2, 2, 2.0),   # earlier deadline
        make_task(3, 2, 3.0),   # same deadline, longer → goes first
    ]
    result = schedule_tasks(tasks, SPOTS, 8.0, TODAY)
    # Task 3 (deadline+2, 3h) before task 2 (deadline+2, 2h)
    ids = [r.task_id for r in result]
    assert ids.index(3) < ids.index(2)
    # Both before task 1 (later deadline)
    assert ids.index(2) < ids.index(1)
    assert ids.index(3) < ids.index(1)


def test_day_overflow():
    # 3 tasks of 2h each, 4h/day → spills to day 2
    tasks = [make_task(i, 10, 2.0) for i in range(1, 4)]
    result = schedule_tasks(tasks, SPOTS, 4.0, TODAY)
    assert result[0].scheduled_date == TODAY
    assert result[1].scheduled_date == TODAY
    assert result[2].scheduled_date == TODAY + __import__("datetime").timedelta(days=1)


def test_overdue_warning():
    # deadline = today (d(0)), 3 tasks × 2h, 4h/day
    # → task 1+2 fit on d(0), task 3 spills to d(1) which is after deadline
    tasks = [make_task(1, 0, 2.0), make_task(2, 0, 2.0), make_task(3, 0, 2.0)]
    result = schedule_tasks(tasks, SPOTS, 4.0, TODAY)
    assert any(r.overdue_warning for r in result)


def test_auto_spot_rotation():
    tasks = [
        TaskInput(id=i, subject="S", task_type="TD",
                  deadline=d(40), duration_hours=1.0,
                  spot_id=None, done=False, missed=0, grace_minutes=0)
        for i in range(1, 5)
    ]
    spots = [SpotInput(id=1, name="A"), SpotInput(id=2, name="B")]
    result = schedule_tasks(tasks, spots, 8.0, TODAY)
    spot_ids = [r.spot_id for r in result]
    assert 1 in spot_ids
    assert 2 in spot_ids


def test_done_tasks_skipped():
    tasks = [
        TaskInput(id=1, subject="S", task_type="TD",
                  deadline=d(35), duration_hours=2.0,
                  spot_id=1, done=True, missed=0, grace_minutes=0),
        make_task(2, 35, 2.0),
    ]
    result = schedule_tasks(tasks, SPOTS, 4.0, TODAY)
    assert len(result) == 1
    assert result[0].task_id == 2


def test_task_longer_than_hours_per_day_does_not_loop_forever():
    # task duration (8h) > hours_per_day (2h) — must terminate without OverflowError
    tasks = [make_task(1, 10, 8.0)]
    result = schedule_tasks(tasks, SPOTS, 2.0, TODAY)
    assert len(result) == 1
    assert result[0].scheduled_date == TODAY


def test_multiple_tasks_longer_than_hours_per_day():
    # three 6h tasks, only 4h/day — each gets its own day
    tasks = [make_task(i, 20, 6.0) for i in range(1, 4)]
    result = schedule_tasks(tasks, SPOTS, 4.0, TODAY)
    assert len(result) == 3
    dates = [r.scheduled_date for r in result]
    # each task falls on a different day
    assert len(set(dates)) == 3
