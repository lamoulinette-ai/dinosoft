"""Hook PreToolUse (Edit, Write, MultiEdit) : secrets, zones protégées et seuil de couverture."""

import re
import sys
from typing import Any

from _hooklib import (
    Decision,
    audit,
    emit,
    pre_tool_output,
    project_dir,
    read_event,
    relative_path,
)

MIN_COVERAGE = 90

SECRET_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
    re.compile(
        r"(?i)\b(api[_-]?key|secret|token|password|passwd)\b\s*[:=]\s*['\"][^'\"\s]{12,}['\"]"
    ),
)

SAFETY_PATHS = ("backend/src/dinosoft/machine/", "backend/src/dinosoft/cam/gcode.py")
HARNESS_PATHS = (
    ".claude/settings.json",
    ".claude/hooks/",
    ".github/",
    ".pre-commit-config.yaml",
    "scripts/",
    "CLAUDE.md",
)
_COVERAGE_RE = re.compile(r"fail_under\s*=\s*(\d+(?:\.\d+)?)")


def new_text(tool_name: str, tool_input: dict[str, Any]) -> str:
    """Texte que l'outil s'apprête à écrire."""
    if tool_name == "Write":
        return str(tool_input.get("content", ""))
    if tool_name == "MultiEdit":
        edits = tool_input.get("edits", [])
        if isinstance(edits, list):
            return "\n".join(str(e.get("new_string", "")) for e in edits if isinstance(e, dict))
        return ""
    return str(tool_input.get("new_string", ""))


def decide(tool_name: str, tool_input: dict[str, Any], rel_path: str) -> Decision | None:
    """Décision pour une écriture de fichier, ou None si elle est permise."""
    name = rel_path.rsplit("/", 1)[-1]
    if name == ".env" or name.startswith(".env."):
        return Decision("deny", "Écriture des fichiers .env interdite (secrets).")
    text = new_text(tool_name, tool_input)
    if any(pattern.search(text) for pattern in SECRET_PATTERNS):
        return Decision(
            "deny", "Contenu ressemblant à un secret : utiliser une variable d'environnement."
        )
    if rel_path == "backend/pyproject.toml":
        for match in _COVERAGE_RE.finditer(text):
            if float(match.group(1)) < MIN_COVERAGE:
                return Decision(
                    "deny", f"Le seuil de couverture ne descend jamais sous {MIN_COVERAGE} %."
                )
    if rel_path.startswith(SAFETY_PATHS):
        return Decision(
            "ask",
            "Zone de sécurité machine : relecture humaine et essai à vide "
            "(broche arrêtée, Z relevé) obligatoires avant tout essai réel.",
        )
    if rel_path.startswith(HARNESS_PATHS):
        return Decision("ask", "Fichier du harnais ou de la CI : accord de l'utilisateur requis.")
    return None


def main() -> int:
    """Point d'entrée du hook."""
    event = read_event()
    tool_input = event.get("tool_input")
    if not isinstance(tool_input, dict):
        return 0
    path_value = tool_input.get("file_path") or tool_input.get("notebook_path") or ""
    rel_path = relative_path(str(path_value), project_dir(event))
    decision = decide(str(event.get("tool_name", "")), tool_input, rel_path)
    if decision is not None:
        audit(event, decision.permission, decision.reason)
        emit(pre_tool_output(decision))
    return 0


if __name__ == "__main__":
    sys.exit(main())
