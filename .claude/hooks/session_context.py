"""Hook SessionStart : donne à l'agent le contexte du dépôt au démarrage."""

import re
import sys
from pathlib import Path

from _hooklib import emit, project_dir, read_event, run

RULES = (
    "Rappels : plan validé avant toute écriture ; glossaire du CLAUDE.md ; aucun commentaire "
    "qui raconte (leçons dans lessons.md) ; suppression = déplacement dans _to_delete/ ; "
    "aucun git push ; messages de commit Conventional Commits en français."
)


def open_items(root: Path) -> list[str]:
    """Points encore ouverts dans docs/decisions.md."""
    decisions = root / "docs" / "decisions.md"
    if not decisions.exists():
        return []
    text = decisions.read_text("utf-8")
    return [m.group(1).strip() for m in re.finditer(r"^- \[ \] (.+)$", text, re.MULTILINE)]


def recent_lessons(root: Path, count: int = 3) -> list[str]:
    """Titres des dernières entrées de lessons.md."""
    lessons = root / "lessons.md"
    if not lessons.exists():
        return []
    titles = re.findall(r"^## (.+)$", lessons.read_text("utf-8"), re.MULTILINE)
    return titles[:count]


def context(root: Path) -> str:
    """Texte de contexte injecté en début de session."""
    branch = run("git branch", ["git", "branch", "--show-current"], root, 30)
    lines = [f"Branche courante : {branch.output.strip() if branch.ok else 'inconnue'}.", RULES]
    items = open_items(root)
    if items:
        lines.append("Points ouverts (docs/decisions.md) : " + " ; ".join(items))
    lessons = recent_lessons(root)
    if lessons:
        lines.append("Dernières leçons (lessons.md) : " + " ; ".join(lessons))
    return "\n".join(lines)


def main() -> int:
    """Point d'entrée du hook."""
    event = read_event()
    emit(
        {
            "hookSpecificOutput": {
                "hookEventName": "SessionStart",
                "additionalContext": context(project_dir(event)),
            }
        }
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
