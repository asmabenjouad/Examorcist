# Examorcit — Steering File

## Concept

Examorcit est une app web d'étude gamifiée pour le hackathon Kiroween.
L'étudiant est un **examorciste** : ses tâches non faites font apparaître des fantômes dans ses lieux d'étude (bibliothèque, café, salle de classe). Terminer une tâche exorcise le fantôme du lieu. L'interface est entièrement en français, le ton est **spooky mais encourageant** — jamais anxiogène.

## Ton et voix

- Registre : mystérieux, légèrement humoristique, jamais culpabilisant.
- Les tâches s'appellent "missions", les lieux "repaires", les points "âmes", le personnage "l'examorciste".
- Les messages de succès sont des formules d'exorcisme ("Le démon du TD de maths a été chassé !").
- Les avertissements de retard sont des "malédictions" ("La bibliothèque est maudite — 3 démons y rôdent").

## Langue

- **UI et templates** : français intégral (labels, messages, ARIA, placeholders).
- **Code** : anglais intégral (noms de variables, fonctions, classes, commentaires, tests).
- Ne jamais mélanger les deux dans un même identifiant.

## Stack technique

- Python 3.12+, FastAPI, Jinja2, HTMX, SQLite via SQLModel.
- JavaScript < 60 lignes au total, sans framework. Uniquement pour : timer de relique côté client, toasts.
- Lancement : `uvicorn app.main:app --reload`.

## Conventions Python

- **Type hints** sur toutes les fonctions publiques.
- **Fonctions pures** pour toute la logique métier (`app/domain/`, `app/render/`) : pas d'effets de bord, pas d'accès à la base, pas d'appels réseau.
- **Pas de logique dans les routes** : les routes appellent une fonction de domaine, puis rendent un template. Cinq lignes max par route.
- **Pas de logique dans les templates** : les templates n'affichent que ce qu'on leur passe, sans calculs.
- **Injection de la date** : jamais `date.today()` dans la logique métier. La date courante est toujours un paramètre explicite.
- Préférer les `dataclass` ou les `NamedTuple` pour les structures intermédiaires (pas de dicts non typés).
- Nommer les fonctions pures à l'infinitif anglais : `schedule_tasks`, `compute_ghost_level`, `calculate_xp`.

## Architecture des modules

```
app/
  main.py          # routes FastAPI uniquement
  models.py        # SQLModel : User, Spot, Task, Relic, Group, GroupMember, Ghost, LootItem, Inventory
  domain/
    scheduler.py   # génération du plan de révision (pure)
    ghosts.py      # niveau de hantise, exorcisme (pure)
    game.py        # XP, âmes, niveaux, boss, butin (pure)
    relics.py      # mini-quêtes de trajet (pure)
    groups.py      # défis collectifs (pure)
  render/
    creature.py    # SVG de la créature (5 stades, pure)
    map.py         # SVG de la carte hantée (pure)
  templates/       # base.html + fragments HTMX
  static/app.css   # CSS du prototype, inchangé
tests/             # pytest, couvrir domain/ en priorité
```

## Règles de rendu SVG

- Les SVG de créature et de carte sont générés par des fonctions Python pures qui retournent une `str`.
- Ils sont injectés dans les templates via `{{ creature_svg | safe }}` et `{{ map_svg | safe }}`.
- Aucun SVG inline dans le HTML statique.

## Règles HTMX

- Chaque action utilisateur (ajouter une tâche, terminer une tâche, acheter un objet) envoie une requête HTMX et reçoit un fragment HTML en réponse.
- Le polling du panneau groupe se fait avec `hx-trigger="every 10s"`.
- Pas de rechargement de page complet sauf navigation initiale.

## Accessibilité

- Rôles ARIA sur la carte SVG et les boutons d'action.
- Focus visible sur tous les éléments interactifs.
- `prefers-reduced-motion` respecté (pas d'animation si activé).
- Navigation clavier complète.

## Tests

- Chaque fonction de `app/domain/` a au moins un test pytest.
- Les tests injectent toujours une date fixe, jamais `date.today()`.
- Les tests sont dans `tests/` avec un fichier par module de domaine.
