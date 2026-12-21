---
name: dinosoft-python
description: Écrire ou modifier le code Python du backend de Dinosoft (Python 3.12+, Pydantic, Pydantic AI, FastAPI, OpenTelemetry, ruff, mypy strict, pytest).
---

# Dinosoft — code Python

## Outils et commandes

Gestion par `uv`, dans `backend/` :

```
uv sync ; uv run ruff check . ; uv run ruff format --check . ; uv run mypy ; uv run pytest
```

(PowerShell : enchaîner avec `;`.) Puis, à la racine : `python scripts/check_file_sizes.py`.

Tout doit passer avant de rendre la main. Ne désactive pas une règle ruff ou mypy pour
faire passer un fichier ; si c'est vraiment nécessaire, commentaire qui explique pourquoi.

## Conventions

- Plan validé avant d'écrire (CLAUDE.md, règle 0) ; vocabulaire du glossaire (CLAUDE.md §3),
  tout nouveau concept y est ajouté avant d'apparaître dans le code.
- 500 lignes au plus par fichier ; une responsabilité par module.
- **Le code ne raconte rien** : docstring = ce que fait la fonction, en une ou deux
  phrases ; ni mesure, ni historique, ni justification. Ces éléments vont dans
  `lessons.md` (non commité, jamais cité dans le code).
- **Aucun paramètre d'usinage en dur** : matériaux dans `materials/data/materials.yaml`,
  valeurs par défaut dans `cam/data/machining.yaml` (modèle `MachiningDefaults`),
  caractéristiques de la machine dans le profil. Les bornes de validation Pydantic
  ne sont pas des paramètres d'usinage.

- Python ≥ 3.12 : `type` alias, `X | None`, `StrEnum`, génériques PEP 695 bienvenus.
- mypy `strict` : toute fonction publique annotée, aucun `Any` qui fuit d'un module.
- Modèles Pydantic v2 avec `extra="forbid"` ; `frozen=True` pour les valeurs.
- Unités : millimètres, mm/min, tr/min, dans les noms de champs quand c'est ambigu
  (`feed_mm_per_min`).
- Docstrings et commentaires en français ; identifiants en anglais.
- Aucun texte destiné à l'utilisateur : lever `DinosoftError(ErrorCode.X, **params)`.
  Tout nouveau code d'erreur est ajouté dans `errors.py` **et** dans les deux fichiers
  `frontend/src/i18n/*.json` (clé `errors.<code>`).
- Bibliothèques non typées (OCP/build123d, OpenCAMLib, OpenCV) : uniquement dans un module
  adaptateur qui expose des types Dinosoft ; c'est le seul endroit où `ignore_missing_imports`
  est toléré.

## OpenTelemetry

- `from dinosoft.telemetry import get_tracer` puis `_tracer = get_tracer(__name__)`.
- Un span `domaine.action` (ex. `cam.facing`, `machine.stream`) autour de chaque opération
  longue, de chaque échange machine et de chaque appel à un modèle de langage
  (Pydantic AI est instrumenté globalement par `Agent.instrument_all()`).
- Attributs préfixés `dinosoft.` (ex. `dinosoft.lines`).

## Pydantic AI

- L'agent reçoit son `Model` en paramètre (injection) ; le modèle par défaut est local,
  via une API compatible OpenAI (`ai/agent.py`).
- Sorties typées par des gabarits Pydantic bornés ; une sortie invalide est redemandée
  (`retries`).
- En test : `pydantic_ai.models.test.TestModel` ou `FunctionModel`, jamais un vrai modèle.
  Les essais avec de vrais modèles portent le marqueur `llm`.

## Traitements longs

- Scripts : opérations indépendantes parallélisées (`--workers`, borné), progression `tqdm`.
- API : un calcul long expose sa progression (rappel `on_progress` côté pilote, puis
  remontée à l'interface).

## Tests

- pytest, un fichier par module, noms qui décrivent le comportement.
- Le matériel est simulé : `machine.fake.FakeGrblTransport`. Les tests qui exigent une
  vraie CNC portent le marqueur `machine` et ne tournent jamais en CI.
- Tout calcul d'usinage a un test sur un cas de référence chiffré.

## Sécurité machine

Toute modification de `machine/` ou `cam/gcode.py` : relecture humaine obligatoire et
essai à vide (broche arrêtée, Z relevé) avant tout essai réel. Le G-code produit commence
par `G21 G90`, monte en Z de sécurité avant tout déplacement rapide et finit par `M5` puis `M30`.
