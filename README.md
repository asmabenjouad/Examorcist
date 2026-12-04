# 👻 Examorcist

> *Exorcise your exams, tame the haunting.*

Examorcist turns exam season into a spooky epic. The student is an **examorcist**: every unfinished task summons a demon in their study spots. Completing a task exorcises it. Earning XP evolves their ghost creature.

Built for the **Kiroween** hackathon with Kiro (spec-driven development).

---

## Concept

| Element | Description |
|---------|-------------|
| 👻 Ghosts | Each overdue task haunts its study spot (level 1–5) |
| 🧙 Examorcist | The player — exorcises demons by completing tasks |
| 🌟 Creature | Evolves through 5 stages based on XP (Tiny glow → King of Shadows) |
| 💀 Boss | One boss per subject with an exam — its health drops with each completed task |
| ✦ Relics | On the map, along the route to each spot — travel mini-quests |
| 🪙 Souls | Currency earned with XP — spendable in the shop |

---

## Installation

```bash
# Clone / copy the Examorcist folder
cd Examorcist

# Create the virtual environment
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # Linux/macOS

# Install dependencies
pip install -e ".[dev]"

# Run the application
uvicorn app.main:app --reload
```

Open [http://localhost:8000](http://localhost:8000) in your browser.

---

## Tests

```bash
pytest tests/ -v
```

The tests cover the 5 domain modules:
- `test_scheduler.py` — revision plan generation
- `test_ghosts.py` — haunting level calculation
- `test_game.py` — XP, levels, bosses, purchases
- `test_relics.py` — mini-quests and grace time
- `test_groups.py` — groups and leaderboard

---

## Architecture

```
app/
  main.py          # FastAPI routes (logic delegated to domain/ modules)
  models.py        # SQLModel tables (SQLite)
  session.py       # itsdangerous signed cookie
  domain/
    scheduler.py   # Pure scheduling (testable, no DB)
    ghosts.py      # Haunting levels (pure)
    game.py        # XP, souls, bosses (pure)
    relics.py      # Travel mini-quests (pure)
    groups.py      # Collaborative groups (pure)
    demo.py        # Demo fixture (pure)
    loot.py        # Loot catalog
  render/
    creature.py    # Creature SVG (5 stages)
    map.py         # Haunted map SVG
  templates/       # Jinja2: base.html + HTMX fragments
  static/
    app.css        # Spooky CSS (Creepster + Nunito, dark theme)
    app.js         # < 60 lines: relic timer + toasts
tests/             # pytest — always with injected dates
```

---

## How Kiro Was Used

This project was developed using **spec-driven development** with Kiro:

1. **Steering file** (`.kiro/steering/examorcit.md`) — defines the concept, the spooky tone, Python conventions (pure functions, type hints, date injection, FR for the UI / EN for the code), the architecture, and the HTMX rules.

2. **requirements.md** — 14 user stories with EARS acceptance criteria, generated and validated before any code.

3. **design.md** — data models, intermediate structures, signatures of all pure functions, FastAPI routes, templates, the < 60-line JS constraint.

4. **tasks.md** — 16 sequential tasks, implemented in order by Kiro.

5. **Pytest hook** (`.kiro/hooks/pytest-on-domain-save.json`) — `pytest tests/ -x -q` runs automatically every time a file in `app/domain/` is saved, for instant feedback.

Kiro respected the constraint of **never coding before the spec is validated** and followed the steering file on every generation (no logic in the routes, no `date.today()` in business logic, SVGs generated in pure Python).
