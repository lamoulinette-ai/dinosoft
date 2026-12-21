"""Fichiers de dessin des pièces, copiés dans le dossier de données."""

import os
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import BinaryIO

from dinosoft.errors import DinosoftError, ErrorCode

PARTS_DIR = "parts"


class PartFileStore:
    """Dessins en ``parts/<recipe_id><extension>``, écrits d'un seul coup."""

    def __init__(self, data_dir: Path) -> None:
        self._data_dir = data_dir
        self._dir = data_dir / PARTS_DIR

    def stage(self, write: Callable[[BinaryIO], None]) -> Path:
        """Écrit un fichier temporaire dans ``parts/`` avec ``write`` et renvoie son chemin.

        Le fichier temporaire est retiré si ``write`` échoue.
        """
        self._dir.mkdir(parents=True, exist_ok=True)
        handle, temporary = tempfile.mkstemp(dir=self._dir, prefix=".upload.", suffix=".tmp")
        try:
            with os.fdopen(handle, "wb") as stream:
                write(stream)
        except BaseException:
            Path(temporary).unlink(missing_ok=True)
            raise
        return Path(temporary)

    def discard(self, staged: Path) -> None:
        """Retire un fichier temporaire."""
        staged.unlink(missing_ok=True)

    def commit(self, staged: Path, recipe_id: str, extension: str) -> str:
        """Remplace le dessin de la recette par le fichier temporaire.

        Renvoie le chemin relatif au dossier de données ; un dessin de la recette dans un
        autre format est retiré.
        """
        name = f"{recipe_id}{extension}"
        os.replace(staged, self._dir / name)
        for previous in self._dir.glob(f"{recipe_id}.*"):
            if previous.name != name:
                previous.unlink(missing_ok=True)
        return f"{PARTS_DIR}/{name}"

    def resolve(self, relative: str) -> Path:
        """Chemin d'un dessin enregistré ; lève ``part.unreadable`` hors de ``parts/``."""
        path = (self._data_dir / relative).resolve()
        if not path.is_relative_to(self._dir.resolve()):
            raise DinosoftError(ErrorCode.PART_UNREADABLE)
        return path
