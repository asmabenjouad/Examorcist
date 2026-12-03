"""FastAPI application — routes only, no business logic."""

from __future__ import annotations

import math
import shutil
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, Form, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlmodel import Session, select

from app.domain import demo as demo_module
from app.domain import game, groups
from app.domain.ghosts import GHOST_DIFFICULTY_RANK, ghost_kind, list_active_ghosts
from app.domain.loot import CATALOGUE
from app.domain.relics import QUEST_CATALOGUE, apply_grace, pick_quest
from app.domain.scheduler import SpotInput, TaskInput, schedule_tasks
from app.models import (
    Ghost,
    Group,
    GroupMember,
    Inventory,
    LootItem,
    Relic,
    Spot,
    Task,
    User,
    create_db_and_tables,
    engine,
    get_session,
)
from app.render.creature import render_creature
from app.render.demons import demon_svg
from app.render.map import GhostRender, RelicRender, SpotRender, render_map
from app.session import (
    SESSION_COOKIE,
    SESSION_MAX_AGE,
    get_current_user,
    sign_user_id,
)

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------

app = FastAPI(title="Examorcit")
BASE_DIR = Path(__file__).parent
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")
templates.env.globals["demon_svg"] = demon_svg

UPLOAD_DIR = BASE_DIR / "static" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

DAYS_EN = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


@app.on_event("startup")
def on_startup() -> None:
    create_db_and_tables()
    _seed_loot()


def _seed_loot() -> None:
    """Insert default loot catalogue if the table is empty. Idempotent."""
    with Session(engine) as db:
        if db.exec(select(LootItem)).first():
            return
        for item_data in CATALOGUE:
            db.add(LootItem(**item_data))
        db.commit()


# ---------------------------------------------------------------------------
# Pure helpers (no DB, no side effects)
# ---------------------------------------------------------------------------

def _today() -> date:
    return date.today()


def _build_task_inputs(tasks: list[Task]) -> list[TaskInput]:
    return [
        TaskInput(
            id=t.id,
            subject=t.subject,
            task_type=t.task_type,
            deadline=t.deadline,
            duration_hours=t.duration_hours,
            spot_id=t.spot_id,
            done=t.done,
            missed=t.missed,
            grace_minutes=t.grace_minutes,
        )
        for t in tasks
    ]


def _build_spot_inputs(spots: list[Spot]) -> list[SpotInput]:
    return [SpotInput(id=s.id, name=s.name) for s in spots]


def _demon_for_difficulty(difficulty: str) -> tuple[str, int]:
    """Return a spot-display species and level for an active task's difficulty."""
    normalized = difficulty if difficulty in GHOST_DIFFICULTY_RANK else "moyen"
    return ghost_kind(normalized)[1], GHOST_DIFFICULTY_RANK[normalized] + 1


# ---------------------------------------------------------------------------
# Context builders
# ---------------------------------------------------------------------------

def _full_ctx(user: User, db: Session, today: date) -> dict:
    """Build the complete template context for base.html and all fragments."""
    tasks_db = list(db.exec(select(Task).where(Task.user_id == user.id)).all())
    spots_db = list(db.exec(select(Spot).where(Spot.user_id == user.id)).all())
    relics_db = list(db.exec(select(Relic).where(Relic.user_id == user.id)).all())

    task_inputs = _build_task_inputs(tasks_db)
    spot_name_map = {s.id: s.name for s in spots_db}
    ghost_states = list_active_ghosts(task_inputs, spot_name_map, today)

    # --- Active task demons shown in the spots list ---
    strongest_task_by_spot: dict[int, Task] = {}
    for task in tasks_db:
        if task.done or task.spot_id is None:
            continue
        strongest = strongest_task_by_spot.get(task.spot_id)
        task_rank = GHOST_DIFFICULTY_RANK.get(task.difficulty, GHOST_DIFFICULTY_RANK["moyen"])
        strongest_rank = (
            GHOST_DIFFICULTY_RANK.get(strongest.difficulty, GHOST_DIFFICULTY_RANK["moyen"])
            if strongest else -1
        )
        if task_rank > strongest_rank:
            strongest_task_by_spot[task.spot_id] = task

    class SpotView:
        def __init__(self, spot: Spot, ghost_level: int, ghost_name: str) -> None:
            self.id = spot.id
            self.name = spot.name
            self.ghost_level = ghost_level
            self.ghost_name = ghost_name

    spots_view = [
        SpotView(
            s,
            _demon_for_difficulty(strongest_task_by_spot[s.id].difficulty)[1]
            if s.id in strongest_task_by_spot else 0,
            _demon_for_difficulty(strongest_task_by_spot[s.id].difficulty)[0]
            if s.id in strongest_task_by_spot else "",
        )
        for s in spots_db
    ]

    # --- Creature ---
    level = game.compute_level(user.xp)
    stage = game.compute_stage(level)
    creature_svg = render_creature(stage, scared=len(ghost_states) > 0, hat_slug=user.active_hat)

    # --- Bosses ---
    boss_states = game.compute_boss_states(task_inputs)

    # --- Plan ---
    spot_inputs = _build_spot_inputs(spots_db)
    scheduled = schedule_tasks(task_inputs, spot_inputs, user.hours_per_day, today)
    ghost_by_task = {g.task_id: g for g in ghost_states}

    days_map: dict[date, list] = {}
    for st in scheduled:
        days_map.setdefault(st.scheduled_date, []).append(st)

    plan_days = []
    for d in sorted(days_map.keys()):
        for st in days_map[d]:
            ghost = ghost_by_task.get(st.task_id)
            st.__dict__["ghost_level"] = ghost.level if ghost else 0
            st.__dict__["ghost_name"] = ghost_kind(ghost.difficulty)[1] if ghost else ""
        plan_days.append({
            "date": d,
            "label": f"{DAYS_EN[d.weekday()]} {d.strftime('%m/%d')}",
            "is_today": d == today,
            "tasks": days_map[d],
        })

    # --- Map ---
    spot_renders = [
        SpotRender(id=s.id, name=s.name, position_x=s.position_x, position_y=s.position_y)
        for s in spots_db
    ]
    ghost_renders = [GhostRender(spot_id=g.spot_id, level=g.level) for g in ghost_states]
    relic_renders = [RelicRender(id=r.id, spot_id=r.spot_id) for r in relics_db if not r.completed]
    map_svg = render_map(spot_renders, ghost_renders, relic_renders)

    # --- Loot ---
    all_loot = list(db.exec(select(LootItem)).all())
    owned_slugs: set[str] = set()
    for inv in db.exec(select(Inventory).where(Inventory.user_id == user.id)).all():
        item = db.get(LootItem, inv.item_id)
        if item:
            owned_slugs.add(item.slug)

    class LootView:
        def __init__(self, item: LootItem, owned: bool) -> None:
            self.id = item.id
            self.slug = item.slug
            self.name_fr = item.name_fr
            self.description_fr = item.description_fr
            self.cost_souls = item.cost_souls
            self.category = item.category
            self.owned = owned

    loot_items = [LootView(item, item.slug in owned_slugs) for item in all_loot]

    # --- Group ---
    membership = db.exec(
        select(GroupMember).where(GroupMember.user_id == user.id)
    ).first()
    group = db.get(Group, membership.group_id) if membership else None
    ranked_members: list = []
    weekly_hours = 0.0
    weekly_progress = 0.0

    if group:
        members_db = list(db.exec(select(GroupMember).where(GroupMember.group_id == group.id)).all())
        member_inputs = []
        for m in members_db:
            u = db.get(User, m.user_id)
            member_inputs.append(
                groups.MemberInput(
                    user_id=m.user_id,
                    pseudo=u.pseudo if u else "?",
                    hours_this_week=m.hours_this_week,
                )
            )
        weekly_hours = sum(mi.hours_this_week for mi in member_inputs)
        weekly_progress = groups.compute_weekly_progress(member_inputs, group.weekly_goal_hours)
        ranked_members = groups.rank_members(member_inputs)

    return {
        "user": user,
        # spots_view is used by spots_list.html AND task_form.html
        "spots": spots_view,
        "bosses": boss_states,
        # creature
        "creature_svg": creature_svg,
        "stage_name": game.get_stage_name(stage),
        "level": level,
        "xp": user.xp,
        "xp_percent": user.xp % 100,
        "souls": user.souls,
        "scared": len(ghost_states) > 0,
        # plan
        "plan_days": plan_days,
        # map
        "map_svg": map_svg,
        # loot
        "loot_items": loot_items,
        # group
        "group": group,
        "weekly_hours": weekly_hours,
        "weekly_progress": weekly_progress,
        "ranked_members": ranked_members,
        # optional error keys — always present so templates never get UndefinedError
        "spot_error": None,
        "task_error": None,
        "group_error": None,
    }


def _t(request: Request, name: str, ctx: dict) -> HTMLResponse:
    """Render a template using the modern Starlette signature."""
    return templates.TemplateResponse(request, name, ctx)


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/", response_class=HTMLResponse)
async def index(
    request: Request,
    user: Optional[User] = Depends(get_current_user),
    db: Session = Depends(get_session),
):
    if not user:
        return _t(request, "onboard.html", {})
    ctx = _full_ctx(user, db, _today())
    return _t(request, "base.html", ctx)


@app.post("/onboard")
async def onboard(
    request: Request,
    pseudo: Optional[str] = Form(default=None),
    hours_per_day: Optional[float] = Form(default=None),
    db: Session = Depends(get_session),
):
    errors: dict = {}
    if not pseudo or not (1 <= len(pseudo.strip()) <= 30):
        errors["error_pseudo"] = "Name must be between 1 and 30 characters."
    if hours_per_day is None or not (0.5 <= hours_per_day <= 12):
        errors["error_hours"] = "Hours must be between 0.5 and 12."
    if errors:
        return _t(request, "onboard.html", errors)

    user = User(pseudo=pseudo.strip(), hours_per_day=hours_per_day)
    db.add(user)
    db.commit()
    db.refresh(user)

    response = RedirectResponse(url="/", status_code=303)
    response.set_cookie(
        key=SESSION_COOKIE, value=sign_user_id(user.id),
        max_age=SESSION_MAX_AGE, httponly=True,
    )
    return response


@app.post("/spots", response_class=HTMLResponse)
async def add_spot(
    request: Request,
    name: str = Form(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
):
    if not user:
        return HTMLResponse(status_code=401)
    name = name.strip()
    spot_error: Optional[str] = None

    existing_spots = list(db.exec(select(Spot).where(Spot.user_id == user.id)).all())
    if not name or not (1 <= len(name) <= 40):
        spot_error = "Name must be between 1 and 40 characters."
    elif len(existing_spots) >= 10:
        spot_error = "Maximum 10 haunts."
    else:
        n = len(existing_spots)
        angle = (n * 137.5) % 360
        px = max(0.05, min(0.95, 0.5 + 0.35 * math.cos(math.radians(angle))))
        py = max(0.05, min(0.85, 0.5 + 0.35 * math.sin(math.radians(angle))))
        spot = Spot(user_id=user.id, name=name, position_x=px, position_y=py)
        db.add(spot)
        db.commit()
        db.refresh(spot)
        relic = Relic(
            user_id=user.id,
            spot_id=spot.id,
            quest_type=QUEST_CATALOGUE[n % len(QUEST_CATALOGUE)].quest_type,
        )
        db.add(relic)
        db.commit()

    ctx = _full_ctx(user, db, _today())
    ctx["spot_error"] = spot_error
    return _t(request, "fragments/spots_list.html", ctx)


@app.delete("/spots/{spot_id}", response_class=HTMLResponse)
async def delete_spot(
    request: Request,
    spot_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
):
    if not user:
        return HTMLResponse(status_code=401)
    spot = db.get(Spot, spot_id)
    if spot and spot.user_id == user.id:
        for task in db.exec(select(Task).where(Task.spot_id == spot_id)).all():
            for ghost in db.exec(select(Ghost).where(Ghost.task_id == task.id)).all():
                db.delete(ghost)
            db.delete(task)
        for relic in db.exec(select(Relic).where(Relic.spot_id == spot_id)).all():
            db.delete(relic)
        db.delete(spot)
        db.commit()
    ctx = _full_ctx(user, db, _today())
    return _t(request, "fragments/spots_list.html", ctx)


@app.get("/spots/{spot_id}/tasks", response_class=HTMLResponse)
async def spot_tasks(
    request: Request,
    spot_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
):
    if not user:
        return HTMLResponse(status_code=401)
    spot = db.get(Spot, spot_id)
    if not spot or spot.user_id != user.id:
        return HTMLResponse("")

    tasks_db = list(db.exec(
        select(Task).where(Task.user_id == user.id, Task.spot_id == spot_id, Task.done == False)
    ).all())
    task_inputs = _build_task_inputs(tasks_db)
    strongest_task = max(
        tasks_db,
        key=lambda task: GHOST_DIFFICULTY_RANK.get(
            task.difficulty, GHOST_DIFFICULTY_RANK["moyen"]
        ),
        default=None,
    )
    ghost_name, ghost_level = (
        _demon_for_difficulty(strongest_task.difficulty)
        if strongest_task else ("", 0)
    )

    scheduled = schedule_tasks(
        task_inputs, [SpotInput(id=spot.id, name=spot.name)], user.hours_per_day, _today()
    )
    sched_map = {s.task_id: s for s in scheduled}

    class TaskView:
        def __init__(self, t: Task, overdue: bool) -> None:
            self.id = t.id
            self.subject = t.subject
            self.task_type = t.task_type
            self.deadline = t.deadline
            self.duration_hours = t.duration_hours
            self.grace_minutes = t.grace_minutes
            self.overdue_warning = overdue
            self.ghost_name, self.ghost_level = _demon_for_difficulty(t.difficulty)

    spot_tasks_view = [
        TaskView(
            t,
            sched_map[t.id].overdue_warning if t.id in sched_map else False,
        )
        for t in tasks_db
    ]
    return _t(request, "fragments/spot_detail.html", {
        "spot": spot,
        "spot_tasks": spot_tasks_view,
        "ghost_level": ghost_level,
        "ghost_name": ghost_name,
    })


@app.post("/tasks", response_class=HTMLResponse)
async def add_task(
    request: Request,
    subject: str = Form(...),
    task_type: str = Form(...),
    deadline: date = Form(...),
    duration_hours: float = Form(...),
    difficulty: str = Form("moyen"),
    spot_id: Optional[str] = Form(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
):
    if not user:
        return HTMLResponse(status_code=401)
    if difficulty not in GHOST_DIFFICULTY_RANK:
        return HTMLResponse(status_code=422)
    sid = int(spot_id) if spot_id and spot_id.strip() else None
    task = Task(
        user_id=user.id,
        subject=subject.strip(),
        task_type=task_type,
        deadline=deadline,
        duration_hours=duration_hours,
        difficulty=difficulty,
        spot_id=sid,
    )
    db.add(task)
    db.commit()
    ctx = _full_ctx(user, db, _today())
    return _t(request, "fragments/plan.html", ctx)


@app.delete("/tasks/{task_id}", response_class=HTMLResponse)
async def delete_task(
    request: Request,
    task_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
):
    if not user:
        return HTMLResponse(status_code=401)
    task = db.get(Task, task_id)
    if task and task.user_id == user.id:
        for ghost in db.exec(select(Ghost).where(Ghost.task_id == task_id)).all():
            db.delete(ghost)
        db.delete(task)
        db.commit()
    ctx = _full_ctx(user, db, _today())
    return _t(request, "fragments/plan.html", ctx)


@app.post("/tasks/{task_id}/done", response_class=HTMLResponse)
async def complete_task(
    request: Request,
    task_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
):
    if not user:
        return HTMLResponse(status_code=401)
    task = db.get(Task, task_id)
    if not task or task.user_id != user.id:
        return HTMLResponse("")

    today = _today()
    task_input = _build_task_inputs([task])[0]
    spot_map: dict[int, str] = {}
    if task.spot_id:
        spot = db.get(Spot, task.spot_id)
        if spot:
            spot_map[spot.id] = spot.name

    ghost_states = list_active_ghosts([task_input], spot_map, today)
    has_ghost = len(ghost_states) > 0

    xp_result = game.build_xp_result(
        current_xp=user.xp,
        duration_hours=task.duration_hours,
        on_site=task.spot_id is not None,
        before_deadline=today <= task.deadline,
        exorcism=has_ghost,
    )

    user.xp += xp_result.xp_earned
    user.souls += xp_result.souls_earned
    task.done = True
    db.add(task)
    db.add(user)

    for ghost in db.exec(select(Ghost).where(Ghost.task_id == task_id)).all():
        db.delete(ghost)

    membership = db.exec(select(GroupMember).where(GroupMember.user_id == user.id)).first()
    if membership:
        membership.hours_this_week += task.duration_hours
        db.add(membership)

    db.commit()

    ctx = _full_ctx(user, db, today)

    if has_ghost:
        toast_msg = f"🔥 The {task.subject} demon has been banished! +{xp_result.xp_earned} XP"
        toast_class = "exorcism"
    else:
        toast_msg = f"✅ {task.subject} complete! +{xp_result.xp_earned} XP"
        toast_class = ""

    plan_html = _t(request, "fragments/plan.html", ctx).body.decode()
    plan_html = plan_html.replace(
        'id="plan"',
        'id="plan" hx-swap-oob="outerHTML"',
        1,
    )
    creature_html = _t(request, "fragments/creature.html", ctx).body.decode()
    bosses_html   = _t(request, "fragments/bosses.html",   ctx).body.decode()
    map_html      = _t(request, "fragments/map.html",      ctx).body.decode()
    spots_html    = _t(request, "fragments/spots_list.html", ctx).body.decode()
    toast_html    = f'<div class="toast {toast_class}" role="status" aria-live="polite">{toast_msg}</div>'

    combined = (
        plan_html
        + f'<div id="creature"      hx-swap-oob="innerHTML">{creature_html}</div>'
        + f'<div id="bosses"        hx-swap-oob="innerHTML">{bosses_html}</div>'
        + f'<div id="map"           hx-swap-oob="innerHTML">{map_html}</div>'
        + f'<div id="spots-list"    hx-swap-oob="innerHTML">{spots_html}</div>'
        + f'<div id="toast-container" hx-swap-oob="beforeend">{toast_html}</div>'
    )
    headers = {"HX-Trigger": f"spot-updated-{task.spot_id}"} if task.spot_id else {}
    return HTMLResponse(content=combined, headers=headers)


@app.get("/relics/{relic_id}/quest", response_class=HTMLResponse)
async def get_quest(
    request: Request,
    relic_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
):
    if not user:
        return HTMLResponse(status_code=401)
    relic = db.get(Relic, relic_id)
    if not relic or relic.user_id != user.id:
        return HTMLResponse("")
    quest = pick_quest(relic.spot_id, relic_id)
    return _t(request, "fragments/quest_modal.html", {
        "quest": quest, "relic_id": relic_id,
        "completed": False, "already_full": False,
    })


@app.post("/relics/{relic_id}/complete", response_class=HTMLResponse)
async def complete_quest(
    request: Request,
    relic_id: int,
    done: Optional[str] = Form(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
):
    if not user:
        return HTMLResponse(status_code=401)
    relic = db.get(Relic, relic_id)
    if not relic or relic.user_id != user.id:
        return HTMLResponse("")

    tasks_db = list(db.exec(
        select(Task).where(Task.user_id == user.id, Task.spot_id == relic.spot_id, Task.done == False)
    ).all())
    grace_result = apply_grace(_build_task_inputs(tasks_db), relic.spot_id, _today())

    if grace_result.already_full:
        return _t(request, "fragments/quest_modal.html", {
            "quest": None, "relic_id": relic_id,
            "completed": False, "already_full": True,
        })

    if grace_result.task_id:
        task = db.get(Task, grace_result.task_id)
        if task:
            task.grace_minutes = min(60, task.grace_minutes + grace_result.grace_added_minutes)
            db.add(task)

    relic.completed = True
    db.add(relic)
    db.commit()

    return _t(request, "fragments/quest_modal.html", {
        "quest": None, "relic_id": relic_id,
        "completed": True, "already_full": False,
    })


@app.post("/relics/{relic_id}/photo", response_class=HTMLResponse)
async def upload_relic_photo(
    request: Request,
    relic_id: int,
    photo: UploadFile = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
):
    if not user or not photo:
        return HTMLResponse(status_code=400)
    relic = db.get(Relic, relic_id)
    if not relic or relic.user_id != user.id:
        return HTMLResponse(status_code=403)

    user_dir = UPLOAD_DIR / str(user.id)
    user_dir.mkdir(parents=True, exist_ok=True)
    ts = int(datetime.utcnow().timestamp())
    dest = user_dir / f"relic_{relic_id}_{ts}.jpg"
    with dest.open("wb") as f:
        shutil.copyfileobj(photo.file, f)

    tasks_db = list(db.exec(
        select(Task).where(Task.user_id == user.id, Task.spot_id == relic.spot_id, Task.done == False)
    ).all())
    grace_result = apply_grace(_build_task_inputs(tasks_db), relic.spot_id, _today())

    if not grace_result.already_full and grace_result.task_id:
        task = db.get(Task, grace_result.task_id)
        if task:
            task.grace_minutes = min(60, task.grace_minutes + grace_result.grace_added_minutes)
            db.add(task)

    relic.completed = True
    db.add(relic)
    db.commit()

    return _t(request, "fragments/quest_modal.html", {
        "quest": None, "relic_id": relic_id,
        "completed": True, "already_full": grace_result.already_full,
    })


@app.get("/loot", response_class=HTMLResponse)
async def loot_panel(
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
):
    if not user:
        return HTMLResponse(status_code=401)
    ctx = _full_ctx(user, db, _today())
    return _t(request, "fragments/loot_panel.html", ctx)


@app.post("/loot/{slug}/buy", response_class=HTMLResponse)
async def buy_loot(
    request: Request,
    slug: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
):
    if not user:
        return HTMLResponse(status_code=401)
    item = db.exec(select(LootItem).where(LootItem.slug == slug)).first()
    if not item:
        return HTMLResponse(status_code=404)
    try:
        user.souls = game.apply_purchase(user.souls, item.cost_souls)
    except ValueError:
        ctx = _full_ctx(user, db, _today())
        return _t(request, "fragments/loot_panel.html", ctx)

    if item.category == "cosmetic":
        user.active_hat = slug
    elif item.category == "theme":
        user.active_theme = slug.replace("theme_", "")
    db.add(user)
    db.add(Inventory(user_id=user.id, item_id=item.id))
    db.commit()
    ctx = _full_ctx(user, db, _today())
    return _t(request, "fragments/loot_panel.html", ctx)


@app.post("/groups", response_class=HTMLResponse)
async def create_group(
    request: Request,
    name: str = Form(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
):
    if not user:
        return HTMLResponse(status_code=401)
    group = Group(code=groups.generate_group_code(), name=name.strip())
    db.add(group)
    db.commit()
    db.refresh(group)
    db.add(GroupMember(group_id=group.id, user_id=user.id))
    db.commit()
    ctx = _full_ctx(user, db, _today())
    return _t(request, "fragments/group_panel.html", ctx)


@app.post("/groups/join", response_class=HTMLResponse)
async def join_group(
    request: Request,
    code: str = Form(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
):
    if not user:
        return HTMLResponse(status_code=401)
    group = db.exec(select(Group).where(Group.code == code.upper().strip())).first()
    group_error: Optional[str] = None

    if not group:
        group_error = f"No group found with code « {code} »."
    else:
        already = db.exec(
            select(GroupMember).where(
                GroupMember.group_id == group.id, GroupMember.user_id == user.id
            )
        ).first()
        if not already:
            db.add(GroupMember(group_id=group.id, user_id=user.id))
            db.commit()

    ctx = _full_ctx(user, db, _today())
    ctx["group_error"] = group_error
    return _t(request, "fragments/group_panel.html", ctx)


@app.get("/groups/panel", response_class=HTMLResponse)
async def group_panel(
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
):
    if not user:
        return HTMLResponse(status_code=401)
    ctx = _full_ctx(user, db, _today())
    return _t(request, "fragments/group_panel.html", ctx)


@app.post("/demo")
async def load_demo(
    request: Request,
    user: Optional[User] = Depends(get_current_user),
    db: Session = Depends(get_session),
):
    today = _today()

    if not user:
        user = User(pseudo="Examorciste", hours_per_day=4)
        db.add(user)
        db.commit()
        db.refresh(user)
        response = RedirectResponse(url="/", status_code=303)
        response.set_cookie(
            key=SESSION_COOKIE, value=sign_user_id(user.id),
            max_age=SESSION_MAX_AGE, httponly=True,
        )
    else:
        for task in db.exec(select(Task).where(Task.user_id == user.id)).all():
            for ghost in db.exec(select(Ghost).where(Ghost.task_id == task.id)).all():
                db.delete(ghost)
            db.delete(task)
        for spot in db.exec(select(Spot).where(Spot.user_id == user.id)).all():
            for relic in db.exec(select(Relic).where(Relic.spot_id == spot.id)).all():
                db.delete(relic)
            db.delete(spot)
        db.commit()
        response = RedirectResponse(url="/", status_code=303)

    demo_data = demo_module.get_demo_data(today)
    created_spots: list[Spot] = []
    for i, ds in enumerate(demo_data.spots):
        spot = Spot(
            user_id=user.id, name=ds.name,
            position_x=ds.position_x, position_y=ds.position_y,
        )
        db.add(spot)
        db.commit()
        db.refresh(spot)
        created_spots.append(spot)
        db.add(Relic(
            user_id=user.id, spot_id=spot.id,
            quest_type=QUEST_CATALOGUE[i % len(QUEST_CATALOGUE)].quest_type,
        ))

    for dt in demo_data.tasks:
        dl = today + timedelta(days=dt.deadline_offset_days)
        sid = created_spots[dt.spot_index].id if dt.spot_index < len(created_spots) else None
        db.add(Task(
            user_id=user.id, subject=dt.subject, task_type=dt.task_type,
            deadline=dl, duration_hours=dt.duration_hours,
            spot_id=sid, done=dt.done, missed=dt.missed,
        ))

    user.xp = demo_data.xp
    user.souls = demo_data.souls
    db.add(user)
    db.commit()

    return response


@app.post("/reset")
async def reset(
    request: Request,
    user: Optional[User] = Depends(get_current_user),
    db: Session = Depends(get_session),
):
    if user:
        for task in db.exec(select(Task).where(Task.user_id == user.id)).all():
            for ghost in db.exec(select(Ghost).where(Ghost.task_id == task.id)).all():
                db.delete(ghost)
            db.delete(task)
        for spot in db.exec(select(Spot).where(Spot.user_id == user.id)).all():
            for relic in db.exec(select(Relic).where(Relic.spot_id == spot.id)).all():
                db.delete(relic)
            db.delete(spot)
        for inv in db.exec(select(Inventory).where(Inventory.user_id == user.id)).all():
            db.delete(inv)
        user.xp = 0
        user.souls = 0
        user.active_hat = None
        user.active_theme = None
        db.add(user)
        db.commit()
    return RedirectResponse(url="/", status_code=303)
