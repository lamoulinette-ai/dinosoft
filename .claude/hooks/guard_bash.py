"""Hook PreToolUse (Bash) : refuse les commandes destructrices ou dangereuses."""

import re
import sys

from _hooklib import Decision, audit, emit, pre_tool_output, read_event

_SEP = r"(?:^|[;&|(]\s*|\s)"

RULES: tuple[tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(_SEP + r"(rm|rmdir|unlink|del|rd|erase|Remove-Item|ri)\b", re.IGNORECASE),
        "Suppression interdite : déplacer le fichier dans _to_delete/ (mv) et le signaler.",
    ),
    (
        re.compile(r"\bgit\s+push\b"),
        "git push interdit aux agents : l'utilisateur pousse lui-même après relecture.",
    ),
    (
        re.compile(
            r"\bgit\s+(reset\s+--hard|clean\b|checkout\s+--\s|restore\b|branch\s+-D|stash\s+(drop|clear))"
        ),
        "Commande git destructrice interdite : proposer la commande à l'utilisateur.",
    ),
    (
        re.compile(r"\bgit\b[^;&|]*\s(--force\b|--force-with-lease\b|-f\b)"),
        "Option --force interdite avec git.",
    ),
    (
        re.compile(r"--no-verify\b|\bpre-commit\s+uninstall\b|core\.hooksPath"),
        "Contournement des vérifications pré-commit interdit.",
    ),
    (
        re.compile(
            _SEP + r"(curl|wget|Invoke-WebRequest|iwr|Invoke-RestMethod|irm)\b", re.IGNORECASE
        ),
        "Accès réseau en ligne de commande interdit : utiliser les outils de recherche web.",
    ),
    (
        re.compile(
            _SEP + r"(cat|type|more|less|head|tail|Get-Content|gc)\s+[^;&|]*\.env\b", re.IGNORECASE
        ),
        "Lecture des fichiers .env interdite (secrets).",
    ),
)


def decide(command: str) -> Decision | None:
    """Décision pour une commande shell, ou None si elle est permise."""
    for pattern, reason in RULES:
        if pattern.search(command):
            return Decision("deny", reason)
    return None


def main() -> int:
    """Point d'entrée du hook."""
    event = read_event()
    tool_input = event.get("tool_input")
    command = tool_input.get("command", "") if isinstance(tool_input, dict) else ""
    decision = decide(str(command))
    if decision is not None:
        audit(event, decision.permission, decision.reason)
        emit(pre_tool_output(decision))
    return 0


if __name__ == "__main__":
    sys.exit(main())
