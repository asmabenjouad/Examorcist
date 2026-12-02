# Examorcit — Requirements

> Version 1.0 — à valider avant tout code.

---

## US-01 · Onboarding de l'examorciste

**En tant qu'** étudiant arrivant pour la première fois,  
**je veux** saisir mon pseudo et mes heures de travail disponibles par jour,  
**afin de** démarrer une session sans créer de compte complexe.

### Critères d'acceptation (EARS)

- **WHEN** l'utilisateur accède à l'app sans cookie de session **THEN** le système affiche le formulaire d'onboarding avant toute autre vue.
- **WHEN** l'utilisateur soumet un pseudo (1–30 caractères) et un nombre d'heures par jour (0,5 à 12) **THEN** le système crée une session via cookie et redirige vers la vue principale.
- **WHERE** le pseudo est vide ou les heures hors plage **THEN** le système affiche un message d'erreur inline sans rechargement.
- **WHILE** une session active existe **THEN** le formulaire d'onboarding n'est pas affiché.

---

## US-02 · Gestion des lieux d'étude (repaires)

**En tant qu'** examorciste,  
**je veux** ajouter, nommer et supprimer mes lieux d'étude habituels,  
**afin que** le planificateur et la carte les connaissent.

### Critères d'acceptation

- **WHEN** l'utilisateur soumet un nouveau lieu (nom 1–40 caractères) **THEN** le système l'enregistre et rafraîchit la liste des lieux via fragment HTMX.
- **WHEN** l'utilisateur supprime un lieu **THEN** le système demande confirmation en deux clics et supprime le lieu ainsi que ses tâches associées.
- **WHERE** aucun lieu n'existe **THEN** le système affiche un message invitant à en ajouter un avant de créer une tâche.
- Le système supporte entre 1 et 10 lieux par utilisateur.

---

## US-03 · Ajout d'une mission (tâche)

**En tant qu'** examorciste,  
**je veux** ajouter une mission avec sa matière, son type, son échéance, sa durée et son lieu,  
**afin que** le planificateur l'intègre dans mon plan de révision.

### Critères d'acceptation

- **WHEN** l'utilisateur soumet le formulaire de mission **THEN** le système valide et enregistre les champs : matière (texte libre), type (TD / Devoir / Examen / Projet / Révision), échéance (date future ou jour même), durée (0,5 à 8 h par pas de 0,5), lieu (liste des repaires de l'utilisateur ou option "auto").
- **WHERE** un champ obligatoire est absent ou invalide **THEN** le système affiche l'erreur en ligne, sans rechargement.
- **WHEN** la mission est enregistrée **THEN** le fragment du plan de la semaine et la carte se mettent à jour via HTMX.
- **WHEN** le lieu est "auto" **THEN** le planificateur assigne les lieux en rotation sur les repaires de l'utilisateur.

---

## US-04 · Génération du plan de révision

**En tant qu'** examorciste,  
**je veux** voir un plan hebdomadaire qui répartit mes missions sur les prochains jours,  
**afin de** savoir quoi faire, quand et où.

### Critères d'acceptation

- **WHEN** le plan est calculé **THEN** le système trie les missions par échéance croissante, puis par durée décroissante à égalité d'échéance.
- **WHEN** le plan est calculé **THEN** les créneaux commencent à 09:00 et respectent le nombre d'heures par jour de l'utilisateur.
- **WHEN** une mission est planifiée au-delà de son échéance **THEN** le système affiche un avertissement de dépassement sur cette mission.
- **WHEN** la date courante dépasse la date planifiée d'une mission non terminée **THEN** le compteur `missed` de cette mission s'incrémente.
- **WHERE** aucune mission n'existe **THEN** le plan affiche un message d'invitation à en créer une.
- La fonction `schedule_tasks` est pure : ses seuls inputs sont les tâches, les lieux, les heures/jour et la date du jour.

---

## US-05 · Fantômes et hantise des repaires

**En tant qu'** examorciste,  
**je veux** voir les fantômes hanter mes repaires quand mes missions sont en retard,  
**afin de** comprendre d'un coup d'œil où la situation est critique.

### Critères d'acceptation

- **WHEN** une mission a un compteur `missed` > 0 ou est en retard après l'échéance (hors temps de grâce) **THEN** le système calcule un niveau de fantôme = min(5, jours_manqués + jours_de_retard).
- **WHEN** le niveau de fantôme est ≥ 1 **THEN** le lieu prévu de la mission affiche 👻 × niveau avec une animation de pulsation sur la carte.
- **WHEN** le niveau de fantôme est ≥ 1 **THEN** la fiche de la mission affiche le même indicateur 👻 × niveau.
- **WHEN** l'utilisateur marque une mission comme terminée **THEN** le fantôme associé est supprimé (exorcisme), la carte et la fiche se mettent à jour via HTMX.
- **WHERE** `prefers-reduced-motion` est activé **THEN** la pulsation est remplacée par un indicateur statique.

---

## US-06 · Exorcisme et récompenses

**En tant qu'** examorciste,  
**je veux** recevoir un bonus d'XP et d'âmes quand j'exorcise un fantôme,  
**afin d'** être récompensé pour avoir rattrapé mon retard.

### Critères d'acceptation

- **WHEN** l'utilisateur termine une mission sans fantôme actif **THEN** le système attribue XP = 20 + 10 × durée_heures + 10 (si "sur place") + 10 (si avant l'échéance).
- **WHEN** l'utilisateur termine une mission avec un fantôme actif (exorcisme) **THEN** le système attribue XP = formule de base + 15 (bonus exorcisme).
- **WHEN** un exorcisme se produit **THEN** le système affiche un toast dédié ("Le démon de [matière] a été chassé !") pendant 3 secondes.
- **WHEN** de l'XP est attribué **THEN** le système attribue autant d'âmes que d'XP gagné, plus le bonus d'exorcisme le cas échéant.
- La fonction `calculate_xp` est pure : (durée, sur_place, avant_échéance, exorcisme) → int.

---

## US-07 · Créature et progression de l'examorciste

**En tant qu'** examorciste,  
**je veux** voir ma créature évoluer au fil de ma progression,  
**afin de** visualiser mon niveau de puissance.

### Critères d'acceptation

- **WHEN** l'XP total change **THEN** le système recalcule le niveau = 1 + XP // 100 et le stade = min(5, niveau).
- Les cinq stades sont : Petite lueur (1), Fantôme (2), Spectre (3), Banshee (4), Roi des ombres (5).
- **WHEN** le stade change **THEN** le SVG de la créature est mis à jour via HTMX.
- **WHEN** au moins un fantôme est actif **THEN** la créature affiche un visage effrayé (variante SVG).
- **WHERE** aucun fantôme n'est actif **THEN** la créature affiche son visage normal.
- Le SVG est généré par la fonction pure `render_creature(stage, scared)` → `str`.

---

## US-08 · Boss d'examen par matière

**En tant qu'** examorciste,  
**je veux** voir la vie du boss de chaque matière diminuer à mesure que j'avance,  
**afin de** visualiser ma progression vers la victoire finale.

### Critères d'acceptation

- **WHEN** une matière a au moins une mission de type "Examen" **THEN** le système crée un boss pour cette matière.
- La vie du boss = somme des heures restantes de toutes les missions de la matière.
- **WHEN** l'utilisateur termine une mission **THEN** la vie du boss de sa matière diminue du nombre d'heures de la mission.
- **WHEN** la vie du boss atteint 0 **THEN** le système déclenche une animation de victoire et attribue une récompense bonus.
- **WHERE** `prefers-reduced-motion` est activé **THEN** l'animation de victoire est remplacée par un message textuel.

---

## US-09 · Reliques de trajet

**En tant qu'** examorciste,  
**je veux** toucher une relique sur la route vers mon lieu d'étude pour débloquer une mini-quête,  
**afin de** transformer mon trajet en moment utile et gagner du temps de grâce.

### Critères d'acceptation

- **WHEN** la carte est affichée **THEN** le système place un symbole ✦ sur la route entre le départ et chaque lieu actif.
- **WHEN** l'utilisateur active une relique **THEN** le système tire au hasard une mini-quête parmi le catalogue et l'affiche.
- Les trois types de mini-quêtes du catalogue initial sont :
  - **Contemplation** : timer de 5 minutes côté client ; le bouton de validation ne s'active qu'à la fin du décompte.
  - **Photo** : upload d'une image (stockée localement, non analysée) ; la soumission de la photo valide la quête.
  - **Lecture** : case à cocher déclarative ("J'ai relu une fiche").
- **WHEN** la mini-quête est validée **THEN** le système ajoute 30 minutes de grâce à la mission la plus urgente du lieu cible qui n'a pas encore atteint 60 minutes de grâce.
- **WHERE** toutes les missions du lieu ont déjà 60 minutes de grâce **THEN** le système affiche un message "Ce repaire est déjà protégé".
- Le catalogue de mini-quêtes est une liste de dataclasses Python, extensible sans modifier la logique.

---

## US-10 · Butin et boutique d'âmes

**En tant qu'** examorciste,  
**je veux** dépenser mes âmes pour acheter des récompenses,  
**afin de** personnaliser ma créature et me récompenser.

### Critères d'acceptation

- **WHEN** l'utilisateur ouvre la boutique **THEN** le système affiche le catalogue avec le coût en âmes et l'état (disponible / déjà acheté / trop cher).
- Le catalogue initial contient au moins : chapeau de créature (cosmétique SVG), thème de couleur alternatif, "pause méritée de 15 min" (récompense déclarative).
- **WHEN** l'utilisateur achète un objet et dispose des âmes suffisantes **THEN** le système débite les âmes, enregistre l'achat et met à jour la créature ou l'interface.
- **WHERE** l'utilisateur n'a pas assez d'âmes **THEN** le bouton d'achat est désactivé avec un message explicite.
- Les achats sont persistés en base (table `Inventory`).

---

## US-11 · Mode groupe

**En tant qu'** examorciste,  
**je veux** créer ou rejoindre un groupe avec un code de 6 caractères,  
**afin de** partager les fantômes de mes lieux et relever des défis collectifs.

### Critères d'acceptation

- **WHEN** l'utilisateur crée un groupe **THEN** le système génère un code de 6 caractères alphanumériques, crée le groupe et y ajoute l'utilisateur.
- **WHEN** l'utilisateur soumet un code de groupe valide **THEN** le système l'ajoute au groupe et rafraîchit le panneau groupe.
- **WHERE** le code est invalide ou le groupe n'existe pas **THEN** le système affiche une erreur inline.
- **WHEN** un membre du groupe a une mission en retard dans un lieu **THEN** ce lieu est marqué comme hanté pour tous les membres du groupe.
- **WHEN** n'importe quel membre termine une mission de groupe dans un lieu hanté **THEN** le lieu est exorcisé pour tout le groupe.
- **WHEN** le défi hebdomadaire collectif est actif **THEN** le panneau affiche la barre de progression commune et le classement des membres par heures travaillées.
- **WHEN** le panneau groupe est affiché **THEN** le système le rafraîchit automatiquement toutes les 10 secondes via HTMX polling (sans WebSocket).

---

## US-12 · Carte hantée (SVG)

**En tant qu'** examorciste,  
**je veux** voir une carte SVG de mes repaires avec leur état de hantise,  
**afin d'** avoir une vue d'ensemble visuelle et interactive.

### Critères d'acceptation

- **WHEN** la carte est rendue **THEN** le système génère un SVG Python avec un nœud par lieu, les reliques sur les routes et les indicateurs de hantise.
- **WHEN** un lieu est hanté **THEN** son nœud pulse (animation CSS) ; sans `prefers-reduced-motion`.
- **WHEN** l'utilisateur clique sur un nœud de lieu **THEN** le système affiche via HTMX les missions planifiées dans ce lieu.
- **WHEN** l'utilisateur clique sur une relique ✦ **THEN** la mini-quête correspondante s'affiche.
- Chaque élément interactif de la carte a un `role` ARIA et est atteignable au clavier.
- Le SVG est généré par la fonction pure `render_map(spots, ghosts, relics)` → `str`.

---

## US-13 · Données de démonstration et réinitialisation

**En tant qu'** examorciste,  
**je veux** charger des données de démo ou tout effacer,  
**afin de** tester l'app ou repartir de zéro.

### Critères d'acceptation

- **WHEN** l'utilisateur clique "Charger une démo" **THEN** le système injecte un jeu de données préconfiguré incluant au moins un fantôme actif à la bibliothèque.
- **WHEN** l'utilisateur clique "Tout effacer" **THEN** le système demande confirmation via un second clic sur un bouton différent ("Confirmer l'effacement").
- **WHEN** l'effacement est confirmé **THEN** le système supprime toutes les missions, lieux, fantômes et inventaire de l'utilisateur et réaffiche la vue vide.
- La démo est définie par une fixture Python pure, pas de données codées en dur dans les routes.

---

## US-14 · Accessibilité et performance

**En tant qu'** utilisateur avec des besoins d'accessibilité ou sur mobile,  
**je veux** une interface navigable au clavier, lisible par lecteur d'écran et rapide,  
**afin de** pouvoir utiliser Examorcit sans friction.

### Critères d'acceptation

- Tous les boutons et éléments interactifs ont un label ARIA ou un texte visible.
- Le focus clavier est visible sur tous les éléments interactifs (outline CSS).
- **WHERE** `prefers-reduced-motion` est activé **THEN** toutes les animations CSS sont désactivées.
- L'interface est utilisable sur écran de 375 px de large (mobile-first).
- Le JavaScript total du projet ne dépasse pas 60 lignes, sans framework.

---

## Hors périmètre (v1)

- Authentification avec mot de passe ou OAuth.
- Notifications push ou email.
- Synchronisation temps réel (WebSockets) — le polling HTMX suffit.
- Analyse ou modération des photos uploadées pour les reliques.
- Application mobile native.
