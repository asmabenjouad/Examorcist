# Examorcit — Tasks

> Ordre d'exécution séquentiel. Chaque tâche est indépendante et testable.

---

## T-01 · Scaffolding du projet

- [ ] Créer `pyproject.toml` avec dépendances : fastapi, uvicorn[standard], sqlmodel, jinja2, python-multipart, itsdangerous, pytest, httpx.
- [ ] Créer l'arborescence : `app/`, `app/domain/`, `app/render/`, `app/templates/fragments/`, `app/static/`, `tests/`.
- [ ] Créer les `__init__.py` nécessaires.
- [ ] Créer `app/static/app.css` (CSS spooky complet).
- [ ] Créer `app/static/app.js` (≤ 60 lignes : timer + toasts).

## T-02 · Modèles SQLModel (`app/models.py`)

- [ ] Définir : User, Spot, Task, Ghost, Relic, Group, GroupMember, LootItem, Inventory.
- [ ] Fonction `create_db_and_tables()` appelée au démarrage.
- [ ] Fonction `get_session()` pour l'injection de dépendance FastAPI.

## T-03 · Session (`app/session.py`)

- [ ] `sign_user_id(user_id) -> str` avec itsdangerous.
- [ ] `read_user_id(token) -> int | None`.
- [ ] Dépendance FastAPI `get_current_user(request) -> User | None`.

## T-04 · Domaine — scheduler (`app/domain/scheduler.py`)

- [ ] Dataclass `TaskInput`, `SpotInput`, `ScheduledTask`.
- [ ] Fonction pure `schedule_tasks(tasks, spots, hours_per_day, today) -> list[ScheduledTask]`.
- [ ] Tests : `tests/test_scheduler.py` (tri, créneaux, lieu auto, overdue_warning, missed).

## T-05 · Domaine — ghosts (`app/domain/ghosts.py`)

- [ ] Dataclass `GhostState`.
- [ ] `compute_ghost_level(missed, deadline, today, grace_minutes) -> int`.
- [ ] `list_active_ghosts(tasks, today) -> list[GhostState]`.
- [ ] Tests : `tests/test_ghosts.py` (niveaux 0→5, temps de grâce, plafond).

## T-06 · Domaine — game (`app/domain/game.py`)

- [ ] Dataclasses `XPResult`, `BossState`.
- [ ] `calculate_xp(duration_hours, on_site, before_deadline, exorcism) -> int`.
- [ ] `compute_level(xp) -> int`, `compute_stage(level) -> int`, `STAGE_NAMES`.
- [ ] `compute_boss_states(tasks) -> list[BossState]`.
- [ ] `apply_purchase(souls, item_cost) -> int`.
- [ ] Tests : `tests/test_game.py` (formule XP, niveaux, boss, achat).

## T-07 · Domaine — relics (`app/domain/relics.py`)

- [ ] Dataclasses `QuestDefinition`, `GraceResult`.
- [ ] `QUEST_CATALOGUE` (3 entrées).
- [ ] `pick_quest(spot_id, seed) -> QuestDefinition`.
- [ ] `apply_grace(tasks, spot_id, today) -> GraceResult`.
- [ ] Tests : `tests/test_relics.py` (sélection déterministe, ajout grâce, plafond 60 min).

## T-08 · Domaine — groups (`app/domain/groups.py`)

- [ ] `generate_group_code() -> str`.
- [ ] `compute_weekly_progress(members, goal_hours) -> float`.
- [ ] `rank_members(members) -> list[MemberInput]`.
- [ ] Tests : `tests/test_groups.py`.

## T-09 · Domaine — demo (`app/domain/demo.py`)

- [ ] Fixture pure `get_demo_data() -> DemoData` (3 lieux, 5 missions, 1 fantôme niveau 2, XP=150).

## T-10 · Rendu SVG — créature (`app/render/creature.py`)

- [ ] `render_creature(stage, scared, hat_slug) -> str` : 5 stades SVG distincts.
- [ ] Variante `scared=True` (yeux écarquillés).
- [ ] Support hat_slug cosmétique (chapeau SVG superposé).

## T-11 · Rendu SVG — carte (`app/render/map.py`)

- [ ] `render_map(spots, ghosts, relics) -> str`.
- [ ] Nœuds interactifs HTMX + ARIA.
- [ ] Reliques ✦ sur les routes.
- [ ] Classe CSS `haunted` sur les nœuds hantés.

## T-12 · Templates Jinja2

- [ ] `base.html` : layout 2 colonnes, HTMX CDN, Google Fonts, app.css, app.js.
- [ ] `fragments/spots_list.html`
- [ ] `fragments/plan.html`
- [ ] `fragments/map.html`
- [ ] `fragments/creature.html`
- [ ] `fragments/bosses.html`
- [ ] `fragments/loot_panel.html`
- [ ] `fragments/group_panel.html`
- [ ] `fragments/quest_modal.html`
- [ ] `fragments/toast.html`
- [ ] `fragments/spot_detail.html`
- [ ] `fragments/onboard.html`

## T-13 · Catalogue de butin (`app/domain/loot.py`)

- [ ] Liste initiale : chapeau sorcière, thème alternatif, pause 15 min.
- [ ] Fonction `get_catalogue() -> list[LootItem]`.
- [ ] Seed de la base au premier démarrage.

## T-14 · Routes FastAPI (`app/main.py`)

- [ ] `GET /` : page principale ou onboarding.
- [ ] `POST /onboard` : créer user + session cookie.
- [ ] `POST /spots`, `DELETE /spots/{id}`, `GET /spots/{id}/tasks`.
- [ ] `POST /tasks`, `DELETE /tasks/{id}`, `POST /tasks/{id}/done`.
- [ ] `GET /plan`, `GET /map`, `GET /creature`.
- [ ] `GET /relics/{id}/quest`, `POST /relics/{id}/complete`, `POST /relics/{id}/photo`.
- [ ] `GET /loot`, `POST /loot/{slug}/buy`.
- [ ] `POST /groups`, `POST /groups/join`, `GET /groups/panel`.
- [ ] `POST /demo`, `POST /reset`.

## T-15 · Intégration finale et CSS

- [ ] Vérifier rendu mobile 375 px.
- [ ] Vérifier `prefers-reduced-motion`.
- [ ] Vérifier focus visible et navigation clavier sur la carte.
- [ ] Compter les lignes JS (≤ 60).
- [ ] Lancer `uvicorn app.main:app --reload` et vérifier l'interface complète.

## T-16 · README

- [ ] Concept + captures d'écran.
- [ ] Installation (`pyproject.toml`, `uvicorn`).
- [ ] Section "Comment Kiro a été utilisé" (specs, steering, hooks).
