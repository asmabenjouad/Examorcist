<<<<<<< HEAD
# 👻 Examorcit

> *Exorcise tes examens, dompte la hantise.*

Examorcit transforme la période d'examens en épopée spooky. L'étudiant est un **examorciste** : chaque tâche non faite fait apparaître un démon dans ses lieux d'étude. Terminer une tâche l'exorcise. Accumuler de l'XP fait évoluer sa créature fantôme.

Réalisé pour le hackathon **Kiroween** avec Kiro (spec-driven development).

---

## Concept

| Élément | Description |
|---------|-------------|
| 👻 Fantômes | Chaque tâche en retard hante son lieu d'étude (niveau 1–5) |
| 🧙 Examorciste | Le joueur — exorcise les démons en complétant ses tâches |
| 🌟 Créature | Évolue en 5 stades selon l'XP (Petite lueur → Roi des ombres) |
| 💀 Boss | Un boss par matière avec examen — sa vie baisse à chaque tâche terminée |
| ✦ Reliques | Sur la carte, sur la route vers chaque lieu — mini-quêtes de trajet |
| 🪙 Âmes | Monnaie gagnée avec l'XP — dépensable en boutique |
| 👥 Groupe | Mode collaboratif avec code de 6 caractères, fantômes partagés |

---

## Installation

```bash
# Cloner / copier le dossier Examorcist
cd Examorcist

# Créer l'environnement virtuel
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # Linux/macOS

# Installer les dépendances
pip install -e ".[dev]"

# Lancer l'application
uvicorn app.main:app --reload
```

Ouvre [http://localhost:8000](http://localhost:8000) dans ton navigateur.

---

## Tests

```bash
pytest tests/ -v
```

Les tests couvrent les 5 modules de domaine :
- `test_scheduler.py` — génération du plan de révision
- `test_ghosts.py` — calcul des niveaux de hantise
- `test_game.py` — XP, niveaux, boss, achats
- `test_relics.py` — mini-quêtes et temps de grâce
- `test_groups.py` — groupes et classement

---

## Architecture

```
app/
  main.py          # Routes FastAPI (logique déléguée aux modules domain/)
  models.py        # Tables SQLModel (SQLite)
  session.py       # Cookie signé itsdangerous
  domain/
    scheduler.py   # Planification pure (testable, sans DB)
    ghosts.py      # Niveaux de hantise (pure)
    game.py        # XP, âmes, boss (pure)
    relics.py      # Mini-quêtes de trajet (pure)
    groups.py      # Groupes collaboratifs (pure)
    demo.py        # Fixture de démonstration (pure)
    loot.py        # Catalogue de butin
  render/
    creature.py    # SVG de la créature (5 stades)
    map.py         # SVG de la carte hantée
  templates/       # Jinja2 : base.html + fragments HTMX
  static/
    app.css        # CSS spooky (Creepster + Nunito, thème sombre)
    app.js         # < 60 lignes : timer de relique + toasts
tests/             # pytest — toujours avec dates injectées
```

---

## Comment Kiro a été utilisé

Ce projet a été développé en **spec-driven development** avec Kiro :

1. **Steering file** (`.kiro/steering/examorcit.md`) — définit le concept, le ton spooky, les conventions Python (fonctions pures, type hints, injection de date, FR pour l'UI / EN pour le code), l'architecture et les règles HTMX.

2. **requirements.md** — 14 user stories avec critères d'acceptation EARS, générés et validés avant tout code.

3. **design.md** — modèles de données, structures intermédiaires, signatures de toutes les fonctions pures, routes FastAPI, templates, contrainte JS < 60 lignes.

4. **tasks.md** — 16 tâches séquentielles, implémentées dans l'ordre par Kiro.

5. **Hook pytest** (`.kiro/hooks/pytest-on-domain-save.json`) — `pytest tests/ -x -q` se lance automatiquement à chaque sauvegarde d'un fichier dans `app/domain/`, pour un feedback immédiat.

Kiro a respecté la contrainte de **ne jamais coder avant validation de la spec** et a suivi le steering file à chaque génération (pas de logique dans les routes, pas de `date.today()` dans la logique métier, SVG générés en Python pur).
=======
# Examorcist
>>>>>>> 21e83027a4e2f95de642cbe3576eafc875bea90d
