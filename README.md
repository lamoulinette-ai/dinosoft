# Dinosoft

**Français** · [English](#english)

Dinosoft est un assistant open source qui permet à un membre de fablab, après une courte
formation, de préparer et lancer un usinage CNC en cinq étapes :
**Brut → Préparation → Fraisage → Finition → Final**.

- Machine agnostique : un pilote par famille de contrôleurs (FluidNC d'abord), un profil
  de machine généré depuis le `config.yaml` de FluidNC.
- Matériaux en fichiers de données partageables (bois d'abord).
- Interface Vue 3 + Quasar, en français par défaut et en anglais.
- Serveur local Python (FastAPI, Pydantic, Pydantic AI, OpenTelemetry).
- Licence GPL 3.

> État : phase 0 (preuve de concept). Rien n'a encore été essayé sur une vraie machine.
> Les valeurs de coupe livrées sont des valeurs de départ à valider.

## Structure

| Dossier     | Contenu                                                                    |
| ----------- | -------------------------------------------------------------------------- |
| `backend/`  | Serveur local Python : recette, pilote machine, calculs d'usinage, API, IA |
| `frontend/` | Interface Vue 3 + Quasar (PWA, puis desktop et mobile)                     |
| `scripts/`  | Outils du dépôt (vérification de la taille des fichiers)                   |
| `.claude/`  | Agents et skills pour le développement multi-agents (Claude Code)          |
| `docs/`     | Décisions et notes de conception                                           |

## Démarrer

Prérequis : Python ≥ 3.12 avec [uv](https://docs.astral.sh/uv/), Node.js 22 ou plus.
Commandes pour PowerShell.

Serveur local (port 8000) :

```powershell
cd backend ; uv sync ; uv run dinosoft
```

Interface, dans un autre terminal :

```powershell
cd frontend ; npm install ; npm run dev
```

## Vérifications (identiques en local et en CI)

```powershell
cd backend ; uv run ruff check . ; uv run ruff format --check . ; uv run mypy ; uv run pytest ; cd ..
cd frontend ; npm run lint:check ; npm run typecheck ; npm test ; npm run build ; cd ..
python scripts/check_file_sizes.py
```

## Livrer un changement

`main` est protégée : tout passe par une pull request, fusionnée en squash quand les
vérifications passent. Une fois : [GitHub CLI](https://cli.github.com/) installé et
connecté (`winget install GitHub.cli ; gh auth login`), scripts PowerShell autorisés
(`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`) et « Allow auto-merge » coché
dans les réglages du dépôt.

```powershell
.\scripts\livrer.ps1 "feat(recipe): modèles du brut"   # branche, commit, PR, fusion auto
.\scripts\synchro.ps1                                  # avant de reprendre le travail
```

## Sécurité

Dinosoft pilote une machine dangereuse. Tout changement du module machine ou du
générateur de G-code exige une relecture humaine et un essai à vide (broche arrêtée,
Z relevé) avant un essai réel.

---

## English

Dinosoft is an open source assistant that lets a fablab member, after a short training,
prepare and run a CNC milling job in five steps: **Stock → Preparation → Milling →
Finishing → Final**. Machine-agnostic (FluidNC first), shareable material data, Vue 3 +
Quasar interface in French and English, local Python server. Licensed under GPL-3.0.
See the French section above for setup and checks.
