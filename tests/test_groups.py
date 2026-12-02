"""Tests for app/domain/groups.py"""

import pytest

from app.domain.groups import MemberInput, compute_weekly_progress, generate_group_code, rank_members


def test_group_code_length():
    code = generate_group_code()
    assert len(code) == 6


def test_group_code_alphanumeric():
    for _ in range(20):
        code = generate_group_code()
        assert code.isalnum()
        assert code == code.upper()


def test_weekly_progress_zero_goal():
    members = [MemberInput(user_id=1, pseudo="A", hours_this_week=5.0)]
    assert compute_weekly_progress(members, 0) == 1.0


def test_weekly_progress_partial():
    members = [
        MemberInput(user_id=1, pseudo="A", hours_this_week=5.0),
        MemberInput(user_id=2, pseudo="B", hours_this_week=5.0),
    ]
    result = compute_weekly_progress(members, 20.0)
    assert result == 0.5


def test_weekly_progress_exceeds_goal():
    members = [MemberInput(user_id=1, pseudo="A", hours_this_week=25.0)]
    result = compute_weekly_progress(members, 20.0)
    assert result == 1.0


def test_rank_members_descending():
    members = [
        MemberInput(user_id=1, pseudo="A", hours_this_week=3.0),
        MemberInput(user_id=2, pseudo="B", hours_this_week=8.0),
        MemberInput(user_id=3, pseudo="C", hours_this_week=5.0),
    ]
    ranked = rank_members(members)
    assert ranked[0].hours_this_week == 8.0
    assert ranked[1].hours_this_week == 5.0
    assert ranked[2].hours_this_week == 3.0


def test_rank_members_empty():
    assert rank_members([]) == []
