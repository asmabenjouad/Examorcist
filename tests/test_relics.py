"""Tests for app/domain/relics.py"""

from datetime import date

import pytest

from app.domain.relics import (
    QUEST_CATALOGUE,
    GraceResult,
    QuestDefinition,
    apply_grace,
    pick_quest,
)
from app.domain.scheduler import TaskInput
from tests.conftest import d


# Anchor: 2024-10-01
TODAY = d(0)


def make_task(id, spot_id, deadline_offset, grace_minutes=0, done=False):
    return TaskInput(
        id=id, subject="S", task_type="TD",
        deadline=d(deadline_offset),
        duration_hours=2.0, spot_id=spot_id,
        done=done, missed=0, grace_minutes=grace_minutes,
    )


def test_catalogue_has_three_entries():
    assert len(QUEST_CATALOGUE) == 3


def test_pick_quest_deterministic():
    q1 = pick_quest(spot_id=1, seed=42)
    q2 = pick_quest(spot_id=1, seed=42)
    assert q1.quest_type == q2.quest_type


def test_pick_quest_varies_by_spot():
    results = {pick_quest(spot_id=i, seed=0).quest_type for i in range(10)}
    assert len(results) > 1


def test_apply_grace_adds_30_minutes():
    tasks = [make_task(1, spot_id=1, deadline_offset=3)]
    result = apply_grace(tasks, spot_id=1, today=TODAY)
    assert result.task_id == 1
    assert result.grace_added_minutes == 30
    assert not result.already_full


def test_apply_grace_caps_at_60():
    tasks = [make_task(1, spot_id=1, deadline_offset=3, grace_minutes=40)]
    result = apply_grace(tasks, spot_id=1, today=TODAY)
    assert result.grace_added_minutes == 20   # 60 - 40


def test_apply_grace_already_full():
    tasks = [make_task(1, spot_id=1, deadline_offset=3, grace_minutes=60)]
    result = apply_grace(tasks, spot_id=1, today=TODAY)
    assert result.already_full
    assert result.task_id is None


def test_apply_grace_picks_most_urgent():
    tasks = [
        make_task(1, spot_id=1, deadline_offset=5),
        make_task(2, spot_id=1, deadline_offset=2),  # more urgent
    ]
    result = apply_grace(tasks, spot_id=1, today=TODAY)
    assert result.task_id == 2


def test_apply_grace_ignores_done_tasks():
    tasks = [
        make_task(1, spot_id=1, deadline_offset=2, done=True),
    ]
    result = apply_grace(tasks, spot_id=1, today=TODAY)
    assert result.already_full


def test_apply_grace_ignores_other_spots():
    tasks = [make_task(1, spot_id=2, deadline_offset=2)]
    result = apply_grace(tasks, spot_id=1, today=TODAY)
    assert result.already_full
