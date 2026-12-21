"""Vérifie qu'aucun fichier source ne dépasse la taille maximale autorisée."""

import sys
from pathlib import Path

MAX_LINES = 500
ROOTS = ("backend/src", "backend/tests", "frontend/src", "frontend/tests", "scripts")
SUFFIXES = {".py", ".ts", ".vue", ".js", ".css"}


def oversized(root: Path) -> list[tuple[Path, int]]:
    """Liste les fichiers source de plus de MAX_LINES lignes sous les dossiers suivis."""
    found: list[tuple[Path, int]] = []
    for folder in ROOTS:
        for path in sorted((root / folder).rglob("*")):
            if path.suffix in SUFFIXES and path.is_file():
                count = len(path.read_text("utf-8").splitlines())
                if count > MAX_LINES:
                    found.append((path.relative_to(root), count))
    return found


def main() -> int:
    """Affiche les fichiers trop longs et renvoie 1 s'il y en a."""
    problems = oversized(Path(__file__).resolve().parent.parent)
    for path, count in problems:
        print(f"{path}: {count} lignes (maximum {MAX_LINES})")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
