# Examorcit — Design

> Version 1.0 — validé après requirements.md

---

## 1. Architecture globale

```
Navigateur
  │  HTML initial (Jinja2)
  │  HTMX fragments (hx-get / hx-post)
  ▼
FastAPI (app/main.py)
  │  appelle domain/ (fonctions pures)
  │  appelle render/ (fonctions pures → SVG str)
  │  lit/écrit SQLite via SQLModel
  ▼
SQLite (examorcist.db)
```

Pas de JavaScript côté serveur. JS limité à deux responsabilités côté client :
1. Timer de relique (compte à rebours 5 min, débloque le bouton).
2. Toasts (affichage 3 s puis disparition).

---

## 2. Modèles de données (SQLModel)

```python
class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    pseudo: str                        # 1–30 chars
    hours_per_day: float               # 0.5–12
    xp: int = 0
    souls: int = 0
    created_at: datetime

class Spot(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    name: str                          # 1–40 chars
    position_x: float = 0.5           # coordonnée SVG normalisée [0,1]
    position_y: float = 0.5

class Task(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    subject: str                       # matière libre
    task_type: str                     # TD/Devoir/Examen/Projet/Révision
    deadline: date
    duration_hours: float              # 0.5–8
    spot_id: int | None = Field(default=None, foreign_key="spot.id")  # None = auto
    scheduled_date: date | None = None
    scheduled_time: time | None = None
    done: bool = False
    missed: int = 0                    # compteur jours manqués
    grace_minutes: int = 0            # 0–60

class Ghost(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    task_id: int = Field(foreign_key="task.id")
    spot_id: int = Field(foreign_key="spot.id")
    level: int                         # 1–5
    group_id: int | None = Field(default=None, foreign_key="group.id")

class Relic(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    spot_id: int = Field(foreign_key="spot.id")
    quest_type: str                    # contemplation/photo/lecture
    completed: bool = False

class Group(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    code: str                          # 6 chars alphanumériques, unique
    name: str
    created_at: datetime
    weekly_goal_hours: float = 20.0

class GroupMember(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    group_id: int = Field(foreign_key="group.id")
    user_id: int = Field(foreign_key="user.id")
    hours_this_week: float = 0.0

class LootItem(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    slug: str                          # identifiant unique ex. "hat_witch"
    name_fr: str
    description_fr: str
    cost_souls: int
    category: str                      # cosmetic/theme/reward

class Inventory(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    item_id: int = Field(foreign_key="lootitem.id")
    purchased_at: datetime
    active: bool = False
```

---

## 3. Domain — structures intermédiaires

```python
# scheduler.py
@dataclass
class ScheduledTask:
    task_id: int
    subject: str
    task_type: str
    deadline: date
    duration_hours: float
    spot_name: str
    scheduled_date: date
    scheduled_time: time
    overdue_warning: bool   # planifié après deadline

# ghosts.py
@dataclass
class GhostState:
    task_id: int
    spot_id: int
    spot_name: str
    level: int              # 1–5

# game.py
@dataclass
class XPResult:
    xp_earned: int
    souls_earned: int
    exorcism_bonus: bool
    new_level: int
    new_stage: int          # 1–5
    stage_name: str

@dataclass
class BossState:
    subject: str
    total_hours: float
    remaining_hours: float
    defeated: bool

# relics.py
@dataclass
class QuestDefinition:
    quest_type: str         # contemplation/photo/lecture
    label_fr: str
    description_fr: str
    duration_seconds: int | None   # None sauf contemplation

@dataclass
class GraceResult:
    task_id: int
    grace_added_minutes: int
    already_full: bool
```

---

## 4. Fonctions pures par module

### `scheduler.py`
```python
def schedule_tasks(
    tasks: list[TaskInput],
    spots: list[SpotInput],
    hours_per_day: float,
    today: date,
) -> list[ScheduledTask]: ...
```
Algorithme :
1. Filtrer les tâches non terminées.
2. Trier : échéance croissante, puis durée décroissante.
3. Remplir les jours à partir de `today`, créneaux depuis 09:00.
4. Lieu "auto" → rotation circulaire sur `spots`.
5. Marquer `overdue_warning = True` si `scheduled_date > deadline`.
6. Incrémenter `missed` si `scheduled_date < today` et tâche non faite.

### `ghosts.py`
```python
def compute_ghost_level(
    missed: int,
    deadline: date,
    today: date,
    grace_minutes: int,
) -> int: ...
# = min(5, missed + max(0, (today - deadline).days - grace_minutes // (60*24)))

def list_active_ghosts(
    tasks: list[TaskInput],
    today: date,
) -> list[GhostState]: ...
```

### `game.py`
```python
def calculate_xp(
    duration_hours: float,
    on_site: bool,
    before_deadline: bool,
    exorcism: bool,
) -> int: ...
# = 20 + 10*duration_hours + (10 if on_site) + (10 if before_deadline) + (15 if exorcism)

def compute_level(xp: int) -> int: ...          # 1 + xp // 100
def compute_stage(level: int) -> int: ...       # min(5, level)
STAGE_NAMES = ["Petite lueur","Fantôme","Spectre","Banshee","Roi des ombres"]

def compute_boss_states(
    tasks: list[TaskInput],
) -> list[BossState]: ...

def apply_purchase(
    souls: int,
    item_cost: int,
) -> int: ...   # retourne les âmes restantes, lève ValueError si insuffisant
```

### `relics.py`
```python
QUEST_CATALOGUE: list[QuestDefinition] = [...]  # 3 entrées initiales

def pick_quest(spot_id: int, seed: int) -> QuestDefinition: ...
# déterministe pour un spot+seed donné

def apply_grace(
    tasks: list[TaskInput],
    spot_id: int,
    today: date,
) -> GraceResult: ...
# trouve la tâche la plus urgente du lieu sans grâce complète, ajoute 30 min
```

### `groups.py`
```python
def generate_group_code() -> str: ...   # 6 chars [A-Z0-9]

def compute_weekly_progress(
    members: list[MemberInput],
    goal_hours: float,
) -> float: ...   # 0.0–1.0

def rank_members(
    members: list[MemberInput],
) -> list[MemberInput]: ...   # tri décroissant par hours_this_week
```

---

## 5. Rendu SVG

### `render/creature.py`
```python
def render_creature(stage: int, scared: bool, hat_slug: str | None) -> str: ...
```
5 stades visuels progressifs (taille, complexité du dessin).
Variante `scared=True` : yeux écarquillés, bouche ouverte.
`hat_slug` : superpose un accessoire cosmétique si acheté.

### `render/map.py`
```python
def render_map(
    spots: list[SpotInput],
    ghosts: list[GhostState],
    relics: list[RelicInput],
) -> str: ...
```
- Fond rectangulaire sombre, coins arrondis.
- Un nœud circulaire par lieu, positionné selon `position_x/y`.
- Lignes entre le point de départ (centre) et chaque lieu.
- Symbole ✦ au milieu de chaque ligne (relique).
- Nœud hanté : classe CSS `haunted` → pulsation via `@keyframes`.
- Chaque nœud : `role="button"`, `tabindex="0"`, `aria-label="[nom] – [n] démons"`.
- `hx-get="/spots/{id}/tasks"` sur chaque nœud.
- `hx-get="/relics/{id}/quest"` sur chaque relique.

---

## 6. Routes FastAPI

| Méthode | Chemin | Fragment retourné |
|---------|--------|-------------------|
| GET | `/` | page complète (base.html) |
| POST | `/onboard` | redirect → `/` |
| POST | `/spots` | `#spots-list` |
| DELETE | `/spots/{id}` | `#spots-list` |
| GET | `/spots/{id}/tasks` | `#spot-detail` |
| POST | `/tasks` | `#plan` + `#map` + `#creature` |
| POST | `/tasks/{id}/done` | `#plan` + `#map` + `#creature` + `#bosses` + toast |
| DELETE | `/tasks/{id}` | `#plan` + `#map` |
| GET | `/plan` | `#plan` |
| GET | `/map` | `#map` |
| GET | `/creature` | `#creature` |
| GET | `/relics/{id}/quest` | `#quest-modal` |
| POST | `/relics/{id}/complete` | `#quest-modal` + `#plan` |
| POST | `/relics/{id}/photo` | `#quest-modal` (upload) |
| GET | `/loot` | `#loot-panel` |
| POST | `/loot/{slug}/buy` | `#loot-panel` + `#creature` |
| POST | `/groups` | `#group-panel` |
| POST | `/groups/join` | `#group-panel` |
| GET | `/groups/panel` | `#group-panel` (polling 10 s) |
| POST | `/demo` | redirect → `/` |
| POST | `/reset` | redirect → `/` |

Chaque route : lire session cookie → charger données → appeler domain → appeler render → retourner fragment Jinja2.

---

## 7. Templates Jinja2

```
templates/
  base.html              # layout 2 colonnes, inclusion HTMX CDN, app.css
  fragments/
    spots_list.html      # liste des repaires + bouton ajout
    plan.html            # plan semaine par jour/créneau
    map.html             # SVG injecté + wrapper ARIA
    creature.html        # SVG créature + barre XP + stade
    bosses.html          # liste boss avec barre de vie
    loot_panel.html      # boutique âmes
    group_panel.html     # panneau groupe + polling
    quest_modal.html     # mini-quête (timer / upload / checkbox)
    toast.html           # toast éphémère (OOB swap HTMX)
    spot_detail.html     # missions d'un lieu (drawer)
```

`base.html` structure :
```
<body>
  <main class="layout">
    <aside class="col-left">
      #creature | #bosses | #spots-list | #loot-panel
    </aside>
    <section class="col-right">
      #map | #task-form | #plan | #group-panel
    </section>
  </main>
  <div id="toast-container" aria-live="polite"></div>
  <div id="quest-modal" role="dialog" aria-modal="true"></div>
</body>
```

---

## 8. JavaScript (≤ 60 lignes)

```javascript
// static/app.js — deux responsabilités uniquement

// 1. Timer de relique
function startRelicTimer(seconds, buttonId) {
  let remaining = seconds;
  const btn = document.getElementById(buttonId);
  btn.disabled = true;
  const iv = setInterval(() => {
    remaining--;
    btn.textContent = `Attendre ${remaining}s`;
    if (remaining <= 0) { clearInterval(iv); btn.disabled = false; btn.textContent = "C'est fait !"; }
  }, 1000);
}

// 2. Toasts (appelé par HTMX afterSettle sur #toast-container)
document.body.addEventListener("htmx:afterSettle", (e) => {
  document.querySelectorAll(".toast").forEach(t => {
    setTimeout(() => t.classList.add("toast--hide"), 3000);
    setTimeout(() => t.remove(), 3400);
  });
});
```

---

## 9. Session et authentification

Cookie de session `examorcist_session` : valeur = `user_id` signé avec `itsdangerous.URLSafeSerializer`.  
Pas de mot de passe, pas de JWT. Durée : 30 jours.  
Middleware FastAPI lit le cookie sur chaque requête et injecte `current_user` dans les routes via `Depends`.

---

## 10. Fichiers statiques et CSS

`static/app.css` : CSS du prototype, inchangé.  
Polices : Creepster (titres), Nunito (corps) — Google Fonts via `<link>` dans `base.html`.  
Thème sombre par défaut, `prefers-color-scheme: light` pour le mode clair.  
Variables CSS pour les thèmes alternatifs achetables en boutique (classe sur `<body>`).

---

## 11. Persistance des images (reliques photo)

Upload stocké dans `static/uploads/{user_id}/` (créé à la volée).  
Nom de fichier : `relic_{relic_id}_{timestamp}.jpg`.  
Pas d'analyse, pas de modération. Taille max : 5 Mo (validée côté serveur).

---

## 12. Données de démo

Fixture Python pure `app/domain/demo.py` :
- 3 lieux : Bibliothèque, Café du coin, Salle B204.
- 5 missions dont 1 en retard de 2 jours (→ fantôme niveau 2 à la Bibliothèque).
- 1 boss actif (Maths, examen dans 5 jours).
- XP = 150 (stade 2 — Fantôme).
