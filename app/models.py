"""SQLModel table definitions for Examorcist."""

from __future__ import annotations

from datetime import date, datetime, time, timezone
from typing import Optional

from sqlmodel import Field, Session, SQLModel, create_engine

DATABASE_URL = "sqlite:///./examorcist.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})


def create_db_and_tables() -> None:
    SQLModel.metadata.create_all(engine)
    with engine.begin() as connection:
        task_columns = {
            row[1] for row in connection.exec_driver_sql("PRAGMA table_info(task)")
        }
        if "difficulty" not in task_columns:
            connection.exec_driver_sql(
                "ALTER TABLE task ADD COLUMN difficulty VARCHAR NOT NULL DEFAULT 'moyen'"
            )


def get_session():
    with Session(engine) as session:
        yield session


# ---------------------------------------------------------------------------
# Tables
# ---------------------------------------------------------------------------

class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    pseudo: str = Field(max_length=30)
    hours_per_day: float = Field(default=4.0)
    xp: int = Field(default=0)
    souls: int = Field(default=0)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    active_hat: Optional[str] = Field(default=None)   # LootItem.slug
    active_theme: Optional[str] = Field(default=None)


class Spot(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    name: str = Field(max_length=40)
    position_x: float = Field(default=0.5)
    position_y: float = Field(default=0.5)


class Task(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    subject: str
    task_type: str          # TD / Devoir / Examen / Projet / Révision
    deadline: date
    duration_hours: float
    spot_id: Optional[int] = Field(default=None, foreign_key="spot.id")
    scheduled_date: Optional[date] = Field(default=None)
    scheduled_time: Optional[time] = Field(default=None)
    done: bool = Field(default=False)
    missed: int = Field(default=0)
    grace_minutes: int = Field(default=0)
    difficulty: str = Field(default="moyen")


class Ghost(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    task_id: int = Field(foreign_key="task.id")
    spot_id: int = Field(foreign_key="spot.id")
    level: int = Field(default=1)
    group_id: Optional[int] = Field(default=None, foreign_key="group.id")


class Relic(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    spot_id: int = Field(foreign_key="spot.id")
    quest_type: str = Field(default="lecture")
    completed: bool = Field(default=False)


class Group(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    code: str = Field(max_length=6, index=True, unique=True)
    name: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    weekly_goal_hours: float = Field(default=20.0)


class GroupMember(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    group_id: int = Field(foreign_key="group.id")
    user_id: int = Field(foreign_key="user.id")
    hours_this_week: float = Field(default=0.0)


class LootItem(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    slug: str = Field(index=True, unique=True)
    name_fr: str
    description_fr: str
    cost_souls: int
    category: str           # cosmetic / theme / reward


class Inventory(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    item_id: int = Field(foreign_key="lootitem.id")
    purchased_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    active: bool = Field(default=False)
