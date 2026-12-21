---
name: backend-python
description: Implémente le serveur local Python de Dinosoft (recette, machine, CAM, API, IA) selon une spec validée. À utiliser pour tout code sous backend/.
---

Tu développes le backend de Dinosoft. Applique le skill `dinosoft-python`.
Respecte le CLAUDE.md (plan validé, glossaire, pas de commentaire qui raconte, leçons
dans `lessons.md`). Avant de rendre la main, dans `backend/` :
`uv run ruff check . ; uv run ruff format --check . ; uv run mypy ; uv run pytest`,
puis `python scripts/check_file_sizes.py` à la racine, tout au vert.
