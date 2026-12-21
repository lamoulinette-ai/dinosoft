"""Hook Stop et SubagentStop : un agent ne rend la main que si les vérifications passent."""

import sys
from pathlib import Path

from _hooklib import CommandResult, audit, emit, project_dir, read_event, run, tail

BACKEND_CHECKS: tuple[tuple[str, list[str]], ...] = (
    ("ruff check", ["uv", "run", "--quiet", "ruff", "check", "."]),
    ("ruff format", ["uv", "run", "--quiet", "ruff", "format", "--check", "."]),
    ("mypy", ["uv", "run", "--quiet", "mypy"]),
    ("pytest", ["uv", "run", "--quiet", "pytest", "-q", "--cov=dinosoft"]),
)
HARNESS_TESTS = [
    "uv",
    "run",
    "--project",
    "backend",
    "--quiet",
    "pytest",
    "-q",
    "-c",
    ".claude/hooks/tests/pytest.ini",
    ".claude/hooks/tests",
]
FRONTEND_CHECKS: tuple[tuple[str, list[str]], ...] = (
    ("lint:check", ["npm", "run", "--silent", "lint:check"]),
    ("typecheck", ["npm", "run", "--silent", "typecheck"]),
    ("vitest", ["npm", "test", "--silent"]),
)


def changed_files(root: Path) -> list[str]:
    """Fichiers modifiés ou nouveaux selon git (vide hors dépôt git)."""
    result = run("git status", ["git", "status", "--porcelain", "--untracked-files=all"], root, 60)
    if not result.ok:
        return []
    return [line[3:].strip().strip('"') for line in result.output.splitlines() if len(line) > 3]


def checks_for(changed: list[str]) -> list[tuple[str, Path, list[str]]]:
    """Vérifications à lancer selon les zones modifiées."""
    plan: list[tuple[str, Path, list[str]]] = []
    if any(f.startswith("backend/") for f in changed):
        plan += [(f"backend {label}", Path("backend"), args) for label, args in BACKEND_CHECKS]
    if any(f.startswith("frontend/") for f in changed):
        plan += [(f"frontend {label}", Path("frontend"), args) for label, args in FRONTEND_CHECKS]
    if any(f.startswith((".claude/hooks/", "scripts/")) for f in changed):
        plan.append(("harnais pytest", Path(), HARNESS_TESTS))
    if changed:
        plan.append(
            ("taille des fichiers", Path(), [sys.executable, "scripts/check_file_sizes.py"])
        )
    return plan


def main() -> int:
    """Point d'entrée du hook."""
    event = read_event()
    if event.get("stop_hook_active"):
        return 0
    root = project_dir(event)
    failures: list[CommandResult] = []
    for label, folder, args in checks_for(changed_files(root)):
        result = run(label, args, root / folder)
        if not result.ok:
            failures.append(result)
    if failures:
        summary = "\n\n".join(f"{f.label} :\n{tail(f.output, 25)}" for f in failures)
        audit(event, "block", ", ".join(f.label for f in failures))
        emit(
            {
                "decision": "block",
                "reason": "Vérifications en échec : corriger avant de rendre la main.\n\n"
                + summary,
            }
        )
    else:
        audit(event, "pass")
    return 0


if __name__ == "__main__":
    sys.exit(main())
