"""Hook PostToolUse (Edit, Write, MultiEdit) : formate, analyse et mesure le fichier modifié."""

import sys
from pathlib import Path

from _hooklib import CommandResult, emit, project_dir, read_event, relative_path, run, tail

MAX_LINES = 500
SOURCE_SUFFIXES = {".py", ".ts", ".vue", ".js", ".css"}
PRETTIER_SUFFIXES = {".ts", ".vue", ".js", ".json", ".css", ".html", ".md"}
ESLINT_SUFFIXES = {".ts", ".vue", ".js"}


def python_checks(root: Path, file: Path) -> list[CommandResult]:
    """Formate puis analyse un fichier Python avec la configuration du dépôt."""
    backend = root / "backend"
    target = str(file)
    run("ruff format", ["uv", "run", "--quiet", "ruff", "format", target], backend)
    return [run("ruff check", ["uv", "run", "--quiet", "ruff", "check", "--fix", target], backend)]


def frontend_checks(root: Path, file: Path) -> list[CommandResult]:
    """Formate puis analyse un fichier de l'interface."""
    frontend = root / "frontend"
    target = str(file)
    results: list[CommandResult] = []
    if file.suffix in PRETTIER_SUFFIXES:
        results.append(
            run("prettier", ["npx", "--no-install", "prettier", "--write", target], frontend)
        )
    in_source = file.is_relative_to(frontend / "src")
    if file.suffix in ESLINT_SUFFIXES and in_source:
        results.append(
            run(
                "eslint",
                ["npx", "--no-install", "eslint", "--fix", "-c", "./eslint.config.js", target],
                frontend,
            )
        )
    return results


def size_problem(file: Path) -> str | None:
    """Message si le fichier source dépasse la taille maximale."""
    if file.suffix not in SOURCE_SUFFIXES or not file.is_file():
        return None
    count = len(file.read_text("utf-8", errors="replace").splitlines())
    if count > MAX_LINES:
        return f"{file.name} : {count} lignes, maximum {MAX_LINES}. Découper le fichier."
    return None


def check(root: Path, rel: str) -> list[str]:
    """Problèmes restants après formatage du fichier modifié."""
    file = root / rel
    if not file.exists():
        return []
    results: list[CommandResult] = []
    if file.suffix == ".py":
        results = python_checks(root, file)
    elif rel.startswith("frontend/"):
        results = frontend_checks(root, file)
    problems = [f"{r.label} :\n{tail(r.output)}" for r in results if not r.ok]
    oversized = size_problem(file)
    if oversized:
        problems.append(oversized)
    return problems


def main() -> int:
    """Point d'entrée du hook."""
    event = read_event()
    tool_input = event.get("tool_input")
    if not isinstance(tool_input, dict) or not tool_input.get("file_path"):
        return 0
    root = project_dir(event)
    rel = relative_path(str(tool_input["file_path"]), root)
    problems = check(root, rel)
    if problems:
        emit({"decision": "block", "reason": f"{rel} :\n" + "\n\n".join(problems)})
    return 0


if __name__ == "__main__":
    sys.exit(main())
