"""Tests for app/domain/game.py"""

import pytest

from app.domain.game import (
    STAGE_NAMES,
    BossState,
    XPResult,
    apply_purchase,
    build_xp_result,
    calculate_xp,
    compute_boss_states,
    compute_level,
    compute_stage,
    get_stage_name,
)
from app.domain.scheduler import TaskInput
from datetime import date


def test_xp_base():
    assert calculate_xp(2.0, False, False, False) == 40  # 20 + 20


def test_xp_on_site():
    assert calculate_xp(2.0, True, False, False) == 50


def test_xp_before_deadline():
    assert calculate_xp(2.0, False, True, False) == 50


def test_xp_exorcism():
    assert calculate_xp(2.0, False, False, True) == 55


def test_xp_all_bonuses():
    assert calculate_xp(2.0, True, True, True) == 75  # 20+20+10+10+15


def test_level_formula():
    assert compute_level(0) == 1
    assert compute_level(99) == 1
    assert compute_level(100) == 2
    assert compute_level(250) == 3


def test_stage_capped_at_5():
    assert compute_stage(1) == 1
    assert compute_stage(5) == 5
    assert compute_stage(10) == 5
    assert compute_stage(100) == 5


def test_stage_names_count():
    assert len(STAGE_NAMES) == 5


def test_get_stage_name():
    assert get_stage_name(1) == "Petite lueur"
    assert get_stage_name(5) == "Roi des ombres"


def test_build_xp_result():
    result = build_xp_result(90, 2.0, True, True, True)
    assert result.xp_earned == 75
    assert result.souls_earned == 75
    assert result.exorcism_bonus is True
    assert result.new_level == compute_level(165)


def _make_task(id, subject, task_type, done, duration):
    return TaskInput(
        id=id, subject=subject, task_type=task_type,
        deadline=date(2024, 11, 10), duration_hours=duration,
        spot_id=1, done=done, missed=0, grace_minutes=0,
    )


def test_boss_states_only_for_exam_subjects():
    tasks = [
        _make_task(1, "Maths", "Examen", False, 3.0),
        _make_task(2, "Maths", "TD", False, 2.0),
        _make_task(3, "Physique", "TD", False, 1.0),
    ]
    bosses = compute_boss_states(tasks)
    subjects = [b.subject for b in bosses]
    assert "Maths" in subjects
    assert "Physique" not in subjects


def test_boss_total_hours():
    tasks = [
        _make_task(1, "Maths", "Examen", False, 3.0),
        _make_task(2, "Maths", "TD", False, 2.0),
    ]
    bosses = compute_boss_states(tasks)
    maths = next(b for b in bosses if b.subject == "Maths")
    assert maths.total_hours == 5.0
    assert maths.remaining_hours == 5.0
    assert not maths.defeated


def test_boss_defeated():
    tasks = [
        _make_task(1, "Maths", "Examen", True, 3.0),
        _make_task(2, "Maths", "TD", True, 2.0),
    ]
    bosses = compute_boss_states(tasks)
    maths = next(b for b in bosses if b.subject == "Maths")
    assert maths.defeated


def test_apply_purchase_success():
    assert apply_purchase(100, 50) == 50


def test_apply_purchase_exact():
    assert apply_purchase(50, 50) == 0


def test_apply_purchase_insufficient():
    with pytest.raises(ValueError):
        apply_purchase(30, 50)
