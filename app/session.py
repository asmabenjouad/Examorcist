"""Session management via signed cookie (itsdangerous)."""

from __future__ import annotations

import os
from typing import Optional

from fastapi import Cookie, Depends
from itsdangerous import BadSignature, URLSafeSerializer
from sqlmodel import Session, select

from app.models import User, get_session

SECRET_KEY = os.environ.get("EXAMORCIST_SECRET", "examorcist-spooky-secret-change-me")
_signer = URLSafeSerializer(SECRET_KEY, salt="session")

SESSION_COOKIE = "examorcist_session"
SESSION_MAX_AGE = 60 * 60 * 24 * 30  # 30 days in seconds


def sign_user_id(user_id: int) -> str:
    return _signer.dumps(user_id)


def read_user_id(token: str) -> Optional[int]:
    try:
        return int(_signer.loads(token))
    except (BadSignature, ValueError):
        return None


def get_current_user(
    examorcist_session: Optional[str] = Cookie(default=None),
    db: Session = Depends(get_session),
) -> Optional[User]:
    if not examorcist_session:
        return None
    user_id = read_user_id(examorcist_session)
    if user_id is None:
        return None
    return db.get(User, user_id)
