# CLAUDE.md — Standards de code et de collaboration · Dinosoft

**Dinosoft** est un assistant open source (GPL-3.0) de préparation et de pilotage CNC
pour fablabs. Un membre formé en courte session doit pouvoir lancer une pièce seul, en
cinq étapes : Brut → Préparation → Fraisage → Finition → Final.
Les décisions qui contraignent le code sont dans `docs/decisions.md`.

```
dinosoft/
├── backend/    # serveur local Python : recette, machine, usinage, API, IA
├── frontend/   # interface Vue 3 + Quasar (PWA, puis desktop et mobile)
├── scripts/    # outils du dépôt (vérifications)
├── docs/       # décisions de conception
└── .claude/    # agents et skills du développement multi-agents
```

Ce fichier définit les règles que Claude suit **systématiquement** dans tout le dépôt.

---

## 0. Règle absolue — Plan avant écriture

**Aucune écriture de code sans plan validé.**

1. Présenter d'abord un **plan** : fichiers à créer ou modifier, structure des modules et
   composants, dépendances introduites, points de décision.
2. **Attendre la validation explicite** de l'utilisateur.
3. Seulement après accord, écrire.

Une ambiguïté ou un choix d'architecture se pose en question avant d'écrire. Une règle
d'usinage floue ou une question encore ouverte est signalée, jamais tranchée en silence.
Dans le développement multi-agents, la spec de l'agent architecte validée par
l'utilisateur tient lieu de plan.

---

## 0 bis. Règle absolue — Les leçons vont dans `lessons.md`, jamais dans le code

**Le code ne raconte rien.** Il dit ce qu'il fait, pas ce qu'on a essayé avant, ni
pourquoi une autre approche a été écartée.

- Une docstring (Python) ou un commentaire de documentation (`/** */` en TypeScript)
  décrit **ce que fait** la fonction, en une ou deux phrases : ni mesure, ni récit
  d'erreur, ni justification de choix.
- Un commentaire (`#`, `//`) n'existe que pour rendre lisible une ligne qui ne l'est pas
  (`# noqa`, `// eslint-disable`, formule dense). Jamais pour argumenter.
- Tout le reste — mesures, arbitrages, alternatives rejetées, pièges, erreurs et leur
  correction, résultats de calibrage — va dans **`lessons.md` à la racine**.

`lessons.md` **n'est pas commité** (`.gitignore`) : le code n'y fait **aucun renvoi**.
Ce qui doit être partagé avec les autres fablabs (une décision qui contraint le code)
va dans `docs/decisions.md`, qui est commité.

Claude tient `lessons.md` à jour au fil de l'eau : dès qu'un arbitrage est tranché, une
mesure obtenue ou une erreur corrigée, il y ajoute une entrée datée.

---

## 0 ter. Règle absolue — Suppression et git selon l'environnement

**Via l'application de bureau (dossier partagé, pont distant)** :

- **Aucune suppression** (`rm`, `rmdir`, `unlink`, écrasement destructif). Un fichier ou
  dossier à supprimer est **déplacé dans `_to_delete/`** à la racine (nom non
  conflictuel si besoin) ; Claude dit ce qu'il y a mis, l'utilisateur vide le dossier.
- **Aucune commande git**, même en lecture : elles laissent des fichiers de verrou
  impossibles à supprimer. Claude **fournit les commandes git** (PowerShell, enchaînées
  avec `;`) et l'utilisateur les lance. Pour livrer, Claude donne la ligne
  `.\scripts\livrer.ps1 "<message Conventional Commits>"` ; pour reprendre,
  `.\scripts\synchro.ps1`.

**Avec Claude Code sur le poste de l'utilisateur** : git autorisé, **une branche par
agent**, jamais de push ni de fusion sans accord de l'utilisateur.

Dépôt distant : `github.com/lamoulinette-ai/dinosoft`.

---

## 1. Exigence de qualité

Code de production :

- Lisible, explicite, nommage clair et cohérent (glossaire §3).
- Pas de code mort, pas de code commenté, pas de duplication, pas de « TODO » laissé.
- Gestion des erreurs explicite, jamais silencieuse.
- Aucun secret ni URL privée en dur ou commité : variables d'environnement.
- Tout code livré est fonctionnel, testé, et passe lint **et** format sans avertissement.

---

## 2. Modularité et taille des fichiers

- Modules et composants réutilisables ; une responsabilité par fichier.
- **Limite : 500 lignes par fichier source** (vérifiée par
  `scripts/check_file_sizes.py`). Au-delà, découper.
- Extraire une fonction ou un composant dès qu'une logique se répète.

---

## 3. Glossaire — vocabulaire du code

Identifiants, champs, routes et clés en **anglais** ; textes affichés en français et en
anglais via i18n. Correspondance obligatoire :

| Français | Code |
|---|---|
| Brut (étape et matière) | `stock` |
| Préparation | `preparation` |
| Fraisage | `milling` |
| Ébauche | `roughing` |
| Finition | `finishing` |
| Final | `final` |
| Recette | `recipe` |
| Pièce | `part` |
| Gabarit de pièce | `part_template` |
| Surfaçage | `facing` |
| Poche | `pocket` |
| Contour | `contour` |
| Surépaisseur | `stock_to_leave` |
| Pas latéral / recouvrement | `stepover` |
| Profondeur de passe | `depth_per_pass` |
| Avance / plongée | `feed` / `plunge` |
| Avance par dent | `chip_load` |
| Vitesse de coupe | `cutting_speed` |
| Vitesse de broche | `spindle_rpm` |
| Broche / défonceuse | `spindle` (`kind`: `pwm`, `relay`, `vfd`, `manual`) |
| Fraise / outil | `tool` |
| Fixation (brides, vis, adhésif, étau) | `fixture` (`clamps`, `screws`, `tape`, `vise`) |
| Point zéro | `work_zero` |
| Palpage / sonde | `probe` |
| Prise d'origine | `homing` |
| Courses | `travel` |
| Profil de machine | `machine_profile` |
| Pilote machine | `machine_driver` |
| Contrôleur | `controller` |
| Rigidité | `rigidity` |
| Matériau | `material` |
| Membre formé | `trained_member` |
| Encadrant | `supervisor` |
| Mode Expert | `expert_mode` |
| Recette brouillon | `recipe_draft` |
| Brouillon vide (ni brut ni pièce) | `empty_draft` |
| Profil actif | `active_profile` |
| Profil d'exemple | `example_profile` |
| Dossier de données | `data_dir` |
| Géométrie de la pièce | `part_geometry` |
| Placement de la pièce | `part_placement` |
| Marge | `margin` |
| Polyligne | `polyline` |
| Boîte englobante | `bounding_box` |

Tout nouveau concept est ajouté à ce tableau **avant** d'apparaître dans le code.

### Libellés affichés en anglais (`en-US.json`)

| Français | English |
|---|---|
| Brut / Préparation / Fraisage / Finition / Final | Stock / Preparation / Milling / Finishing / Final |
| Surfaçage / Ébauche / Contour | Facing / Roughing / Contour |
| Point zéro / Palpage | Zero point / Probing |
| Encadrant / Membre formé | Supervisor / Trained member |
| Mode Expert | Expert mode |
| Recette brouillon / Profil d'exemple | Draft recipe / Example profile |
| Brouillon vide | Empty draft |
| Pièce / Marge / Placement | Part / Margin / Placement |
| Prête / En mouvement / En pause / Alarme / Déconnectée | Ready / Moving / Paused / Alarm / Disconnected |

Langue de l'interface : français par défaut, anglais fourni, choix mémorisé. Le serveur
ne stocke et ne renvoie que des codes ; les noms de matériaux sont des clés
(`materials.<id>`).

---

## 4. Paramètres d'usinage paramétrables

Les valeurs d'usinage évoluent (calibrage sur machine, retours des fablabs). Elles ne
sont **jamais codées en dur** :

- Matériaux (vitesse de coupe, avance par dent, facteur de profondeur) :
  `backend/src/dinosoft/materials/data/materials.yaml`.
- Paramètres par défaut (plage de broche, plongée, surfaçage, Z de sécurité, temporisation
  de broche) : `backend/src/dinosoft/cam/data/machining.yaml`.
- Caractéristiques de la machine : profil de machine (`machine_profile`).

Une règle de calcul n'existe **qu'à un seul endroit, côté serveur** ; l'interface affiche,
elle ne recalcule pas. Toute formule (vitesses et avances, trajectoires, temps estimé)
est couverte par des **tests chiffrés**, cas limites compris (outil plus large que le
brut, profondeur supérieure à l'épaisseur, broche manuelle).

---

## 5. Standard Python — serveur (`backend/`)

- Python ≥ 3.12, dépendances figées par `uv` (`pyproject.toml` + `uv.lock`).
- Packages par domaine : `recipe/`, `machine/`, `materials/`, `cam/`, `ai/`, `api/`.
- **Type hints partout**, mypy `strict` ; bibliothèques non typées (OCP/build123d,
  OpenCAMLib, OpenCV) uniquement derrière un adaptateur typé.
- Ruff (`check` + `format`), zéro avertissement. Docstrings sur modules, classes et
  fonctions publiques (voir règle 0 bis).
- Pydantic v2 pour les modèles, la configuration et l'API (`extra="forbid"`).
- Erreurs métier : `DinosoftError(ErrorCode.X, **params)`, jamais une phrase.
- **OpenTelemetry** : un span `domaine.action` autour de chaque opération longue,
  échange machine et appel de modèle de langage.
- **Pydantic AI** : modèle injecté, sorties typées et bornées ; en test `TestModel` ou
  `FunctionModel`, jamais un vrai modèle (marqueur `llm`).
- Matériel simulé en test (`machine/fake.py`) ; un test qui exige une vraie CNC porte le
  marqueur `machine` et ne tourne jamais en CI.

## 6. Standard interface (`frontend/`)

- Vue 3 `<script setup lang="ts">`, TypeScript strict, Quasar, Pinia (stores « setup »).
- **Aucun texte en dur** (`@intlify/vue-i18n/no-raw-text` en erreur) ; chaque clé existe
  dans `fr-FR.json` **et** `en-US.json`.
- **Thème centralisé** : couleurs de marque dans `quasar.config.ts`
  (`framework.config.brand`) ; aucune couleur, taille de police ou police en dur dans un
  composant. États machine : `STATUS_LOOK` (couleur **et** icône **et** libellé).
- Aucune tâche d'interface sans maquette validée (skill `dinosoft-ux-ui`).
- Cibles tactiles ≥ 48 px, texte ≥ 16 px, accessibilité WCAG 2.2 AA.

---

## 7. Sécurité machine, licences et contenu — garde-fous

- **Sécurité machine** : tout changement de `machine/` ou de `cam/gcode.py` exige une
  relecture humaine et un essai à vide (broche arrêtée, Z relevé) avant un essai réel.
  Le G-code commence par `G21 G90`, monte au Z de sécurité avant tout rapide, finit par
  `M5` puis `M30`. Pause et arrêt restent toujours possibles.
- **Licences** : toute dépendance est compatible GPL-3.0 ; les briques GPL externes
  (CAMotics, firmware) restent des programmes séparés ; les briques non commerciales
  (CAD-Recode) sont des extensions facultatives, désactivées par défaut.
- **Marques** : aucune copie d'interface, de logo ou de nom d'un logiciel commercial
  (Fusion, etc.) dans l'application, la documentation ou les assets.
- **Hors ligne** : aucun usinage ne dépend d'internet.

---

## 8. Traitements longs

- Scripts (banc d'essai des modèles, calibrage, traitements de photos) : opérations
  indépendantes **parallélisées** avec un nombre de workers borné et configurable
  (`--workers`), barre de progression `tqdm` (y compris en parallèle).
- Application : tout calcul long (trajectoires 3D, photogrammétrie, envoi d'un programme)
  remonte sa progression à l'interface.

---

## 9. Hygiène générale

- Commits au format **Conventional Commits**, description en français :
  `type(portée): description` avec `feat`, `fix`, `docs`, `style`, `refactor`, `perf`,
  `test`, `build`, `ci`, `chore` ou `revert` (ex. `feat(cam): surfaçage en spirale`).
  Vérifié par pre-commit. Identité : `Sélim Trabelsi <contact@lamoulinette.ai>`.
- **Couverture des tests du serveur ≥ 90 %** (`fail_under` dans `backend/pyproject.toml`) ;
  ce seuil ne baisse jamais.
- Un reformatage de rattrapage se fait **dans un commit isolé**.
- `.gitignore` soigné : environnements, dépendances, builds, caches, secrets,
  `lessons.md`, `_to_delete/`.
- README à la racine et par sous-projet : but, prérequis, installation, lancement.

---

## 10. Flux de travail et vérifications

1. Claude propose un **plan** (ou la spec de l'architecte).
2. L'utilisateur **valide**.
3. Claude écrit en respectant ces standards et met `lessons.md` à jour.
4. Claude **vérifie** tout ce qui suit avant de présenter le résultat.

Terminal **PowerShell** : enchaîner avec `;`, jamais `&&`. Lancer depuis le dossier du
sous-projet touché.

Serveur (`backend/`) :

```
uv run ruff check . ; uv run ruff format --check . ; uv run mypy ; uv run pytest
```

Interface (`frontend/`) :

```
npm run lint:check ; npm run typecheck ; npm test ; npm run build
```

Taille des fichiers (racine) :

```
python scripts/check_file_sizes.py
```

**La vérification du format fait partie de la vérification, au même titre que le lint.**

## Harnais des agents

Les règles ci-dessus sont appliquées mécaniquement, pas seulement demandées : permissions
et hooks Claude Code (`.claude/settings.json`, `.claude/hooks/`), pre-commit, CI et
protections GitHub. Fonctionnement, installation et réglages : `docs/harnais.md`.
Un hook qui bloque une action donne la raison : la respecter, ne jamais le contourner.

## Skills du projet (`.claude/skills/`)

| Skill | Pour |
|---|---|
| `dinosoft-architecture` | découper le travail, écrire specs et contrats |
| `dinosoft-python` | tout code du serveur |
| `dinosoft-frontend` | tout code de l'interface |
| `dinosoft-ux-ui` | concevoir un écran avant son code |
| `dinosoft-revue` | relire une contribution |
