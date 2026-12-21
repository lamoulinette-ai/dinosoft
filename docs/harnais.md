# Harnais des agents

Le `CLAUDE.md` dit aux agents ce qu'ils doivent faire ; le harnais les empêche de faire
autrement. Il a cinq couches, de la plus proche de l'agent à la plus lointaine. Tous les
outils utilisés sont gratuits.

## 1. Permissions Claude Code (`.claude/settings.json`)

| Catégorie | Exemples |
| --- | --- |
| Autorisé sans demander | vérifications (`uv run ruff/mypy/pytest`, `npm run lint:check/typecheck/build`, `npm test`), `git status/diff/log` |
| Avec accord de l'utilisateur | `git add`, `git commit`, changement de branche, `uv add`, `npm install <paquet>`, `pre-commit` |
| Interdit | `rm`, `rmdir`, `git push`, `git reset --hard`, `git clean`, `curl`, `wget`, lecture et écriture des `.env` |

Le mode qui contourne les permissions est désactivé (`disableBypassPermissionsMode`).
Les réglages personnels vont dans `.claude/settings.local.json` (non commité).

## 2. Hooks (`.claude/hooks/`, Python, testés)

| Moment | Script | Effet |
| --- | --- | --- |
| Début de session | `session_context.py` | injecte branche, rappels des règles, points ouverts, dernières leçons |
| Avant une commande | `guard_bash.py` | refuse suppression, `git push`, git destructeur, `--force`, `--no-verify`, réseau, lecture des `.env` |
| Avant une écriture | `guard_edit.py` | refuse secrets et `.env`, refuse toute baisse du seuil de couverture ; demande l'accord pour `machine/`, `cam/gcode.py` et les fichiers du harnais |
| Après une écriture | `after_edit.py` | formate et analyse le fichier (ruff, prettier, eslint), signale plus de 500 lignes |
| Après chaque outil | `audit_log.py` | journal local `.claude/logs/audit.jsonl` (non commité) |
| Fin de tâche (agent et sous-agent) | `quality_gate.py` | lance les vérifications des zones modifiées ; l'agent ne rend pas la main tant qu'elles échouent |

Les hooks s'exécutent avec `uv run --python 3.12` : `uv` doit être installé.
Tests : `uv run --project backend pytest -c .claude/hooks/tests/pytest.ini .claude/hooks/tests`.

## 3. Agents (`.claude/agents/`)

Chaque agent a un rôle et des outils limités : l'architecte et le designer n'ont pas de
shell, le relecteur ne modifie pas le code. Pour travailler en parallèle, chaque agent a
son propre worktree et sa branche :

```powershell
git worktree add ..\dinosoft-backend -b feat/backend-etape-brut ; git worktree add ..\dinosoft-frontend -b feat/frontend-etape-brut
```

## 4. Barrière Git (pre-commit)

Installation, une fois par poste :

```powershell
cd backend ; uv sync ; cd .. ; uv run --project backend pre-commit install
```

À chaque commit : espaces et fins de ligne, YAML/JSON/TOML valides, fichiers volumineux,
clés privées, secrets (gitleaks), ruff, mypy, prettier + eslint, taille des fichiers,
licences (si les dépendances changent), format Conventional Commits du message.

## 5. GitHub

La CI (`.github/workflows/ci.yml`) rejoue tout : harnais, secrets, serveur (couverture
≥ 90 %, failles connues des dépendances, licences), interface (failles, licences, build).
CodeQL analyse le code chaque semaine et à chaque pull request (gratuit pour un dépôt
public). Dependabot propose les mises à jour chaque semaine.

Réglages à faire une fois dans GitHub (Settings du dépôt) :

- [ ] Branches → règle sur `main` : pull request obligatoire, statuts requis (jobs de la
      CI et CodeQL), historique linéaire, pas de push forcé ni de suppression
- [ ] Code security → Dependabot alerts et security updates activés
- [ ] Code security → Secret scanning et push protection activés (gratuits en public)

Avec un seul mainteneur, GitHub ne permet pas d'approuver sa propre pull request :
l'approbation obligatoire des `CODEOWNERS` ne s'active qu'à l'arrivée d'un second
mainteneur. D'ici là, la relecture humaine passe par la check-list du modèle de pull
request.

## Surveillance des agents (facultatif)

Claude Code peut exporter sa télémétrie en OpenTelemetry vers le même collecteur que le
serveur Dinosoft. À activer dans `.claude/settings.local.json` :

```json
{
  "env": {
    "CLAUDE_CODE_ENABLE_TELEMETRY": "1",
    "OTEL_METRICS_EXPORTER": "otlp",
    "OTEL_LOGS_EXPORTER": "otlp",
    "OTEL_EXPORTER_OTLP_PROTOCOL": "http/protobuf",
    "OTEL_EXPORTER_OTLP_ENDPOINT": "http://localhost:4318"
  }
}
```

## Bac à sable

Le bac à sable de Claude Code isole les commandes du système de fichiers et du réseau.
Il n'est pas activé dans la configuration commune, car sa prise en charge dépend du
système. Si la documentation Claude Code (page « Sandboxing ») l'indique disponible sur
le poste, l'activer dans `.claude/settings.local.json` avec `"sandbox": { "enabled": true }`.
