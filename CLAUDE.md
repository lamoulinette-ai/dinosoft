# Dinosoft — consignes pour les agents

Dinosoft : assistant open source (GPL-3.0) de préparation et de pilotage CNC pour fablabs.
Un membre formé en courte session doit pouvoir lancer une pièce seul, en cinq étapes :
`stock` (Brut) → `preparation` → `milling` (Fraisage) → `finishing` (Finition) → `final`.

## Arborescence

- `backend/src/dinosoft/` — serveur local Python
  - `recipe/` recette Pydantic (format de projet partageable, sans texte localisé)
  - `machine/` pilote agnostique (`driver.py`), famille grbl/FluidNC (`grbl.py`),
    faux contrôleur (`fake.py`), profil depuis `config.yaml` FluidNC (`profile.py`)
  - `materials/` bibliothèque de matériaux (données YAML)
  - `cam/` vitesses et avances, trajectoires, post-processeur G-code
  - `ai/` gabarits de pièces + agent Pydantic AI
  - `api/` FastAPI (le schéma OpenAPI est le contrat avec l'interface)
- `frontend/` Vue 3 + Quasar + Pinia + vue-i18n
- `docs/decisions.md` décisions qui contraignent le code

## Commandes

```bash
cd backend && uv sync && uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest
cd frontend && npm install && npm run lint:check && npm run typecheck && npm test && npm run build
```

Ne rends jamais la main avec une de ces vérifications en échec.

## Règles non négociables

1. **Python ≥ 3.12**, mypy `strict`, ruff, pytest. Bibliothèques sans types (OCP, OpenCAMLib,
   OpenCV) uniquement derrière un adaptateur typé.
2. **OpenTelemetry** : un span autour de chaque opération longue ou machine.
3. **i18n** : aucun texte en dur dans l'interface ; toute clé existe en `fr-FR` et `en-US`.
   Le serveur ne renvoie jamais de phrase : un `ErrorCode` + des paramètres.
4. **Sécurité machine** : tout changement de `machine/` ou `cam/gcode.py` exige une revue
   humaine et un essai à vide. Aucun test automatique ne pilote une vraie CNC
   (marqueur `machine`, jamais en CI).
5. **Contrat avant le code** : les modèles Pydantic et l'API se décident avant l'interface.
6. **UX** : aucune tâche frontend sans maquette validée (skill `dinosoft-ux-ui`).
7. **Licences** : toute nouvelle dépendance est vérifiée (compatible GPL-3.0). Les briques
   GPL externes (CAMotics, firmware) restent des programmes séparés.
8. Un agent, une branche ; la fusion passe par la CI et une validation humaine.

## Skills du projet (`.claude/skills/`)

| Skill | Pour |
| --- | --- |
| `dinosoft-architecture` | découper le travail, écrire specs et contrats |
| `dinosoft-python` | tout code du backend |
| `dinosoft-frontend` | tout code de l'interface |
| `dinosoft-ux-ui` | concevoir un écran avant son code |
| `dinosoft-revue` | relire une contribution |
