"""Tests for app/domain/ghosts.py"""

from datetime import date

import pytest

from app.domain.ghosts import GhostState, compute_ghost_level, list_active_ghosts
from app.domain.scheduler import TaskInput


TODAY = date(2024, 10, 28)


def test_no_missed_no_overdue():
    level = compute_ghost_level(missed=0, deadline=date(2024, 11, 5), today=TODAY, grace_minutes=0)
    assert level == 0


def test_missed_days_increase_level():
    level = compute_ghost_level(missed=3, deadline=date(2024, 11, 5), today=TODAY, grace_minutes=0)
    assert level == 3


def test_overdue_days_increase_level():
    # deadline was 2 days ago
    level = compute_ghost_level(missed=0, deadline=date(2024, 10, 26), today=TODAY, grace_minutes=0)
    assert level == 2


def test_combined_capped_at_5():
    level = compute_ghost_level(missed=3, deadline=date(2024, 10, 24), today=TODAY, grace_minutes=0)
    assert level == 5


def test_grace_minutes_reduce_overdue():
    # deadline 1 day ago, grace = 60 min (= 0 full days) → still 1 overdue day
    level = compute_ghost_level(missed=0, deadline=date(2024, 10, 27), today=TODAY, grace_minutes=60)
    # 60 min = 0 full days grace → overdue_days = 1
    assert level == 1


def test_grace_minutes_full_day():
    # 1440 min = 1 full day grace → deadline 1 day ago, fully covered
    level = compute_ghost_level(missed=0, deadline=date(2024, 10, 27), today=TODAY, grace_minutes=1440)
    assert level == 0


def test_list_active_ghosts_returns_only_haunted():
    tasks = [
        TaskInput(id=1, subject="Maths", task_type="TD",
                  deadline=date(2024, 10, 26), duration_hours=2.0,
                  spot_id=1, done=False, missed=2, grace_minutes=0),
        TaskInput(id=2, subject="Physique", task_type="TD",
                  deadline=date(2024, 11, 10), duration_hours=1.0,
                  spot_id=2, done=False, missed=0, grace_minutes=0),
    ]
    spots = {1: "Bibli", 2: "Café"}
    ghosts = list_active_ghosts(tasks, spots, TODAY)
    assert len(ghosts) == 1
    assert ghosts[0].task_id == 1
    assert ghosts[0].spot_id == 1
    assert ghosts[0].level >= 1


def test_done_task_no_ghost():
    tasks = [
        TaskInput(id=1, subject="Maths", task_type="TD",
                  deadline=date(2024, 10, 20), duration_hours=2.0,
                  spot_id=1, done=True, missed=5, grace_minutes=0),
    ]
    ghosts = list_active_ghosts(tasks, {1: "Bibli"}, TODAY)
    assert len(ghosts) == 0
