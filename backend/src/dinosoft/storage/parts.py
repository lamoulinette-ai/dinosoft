"""Fichiers de dessin des pièces, copiés dans le dossier de données."""

import os
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import BinaryIO

from dinosoft.errors import DinosoftError, ErrorCode
from dinosoft.storage.json_files import replace_file, sync_file

PARTS_DIR = "parts"


class PartFileStore:
    """Dessins en ``parts/<recipe_id><extension>``, écrits d'un seul coup."""

    def __init__(self, data_dir: Path) -> None:
        self._data_dir = data_dir
        self._dir = data_dir / PARTS_DIR

    def stage(self, write: Callable[[BinaryIO], None]) -> Path:
        """Écrit un fichier temporaire dans ``parts/`` avec ``write``, le synchronise sur le
        disque et renvoie son chemin ; le fichier temporaire est retiré si l'écriture échoue.
        """
        self._dir.mkdir(parents=True, exist_ok=True)
        handle, temporary = tempfile.mkstemp(dir=self._dir, prefix=".upload.", suffix=".tmp")
        try:
            with os.fdopen(handle, "wb") as stream:
                write(stream)
                sync_file(stream)
        except BaseException:
            Path(temporary).unlink(missing_ok=True)
            raise
        return Path(temporary)

    def discard(self, staged: Path) -> None:
        """Retire un fichier temporaire."""
        staged.unlink(missing_ok=True)

    def commit(self, staged: Path, recipe_id: str, extension: str) -> str:
        """Remplace le dessin ``<recipe_id><extension>`` par le fichier temporaire et renvoie
        son chemin relatif au dossier de données.
        """
        name = f"{recipe_id}{extension}"
        replace_file(staged, self._dir / name)
        return f"{PARTS_DIR}/{name}"

    def remove_others(self, recipe_id: str, kept: str) -> list[Path]:
        """Retire les dessins de la recette autres que ``kept`` (chemin relatif) et renvoie
        leurs chemins absolus.
        """
        return self._remove(recipe_id, Path(kept).name)

    def remove_all(self, recipe_id: str) -> list[Path]:
        """Retire tous les dessins de la recette et renvoie leurs chemins absolus."""
        return self._remove(recipe_id, None)

    def _remove(self, recipe_id: str, kept_name: str | None) -> list[Path]:
        removed = [
            previous.resolve()
            for previous in self._dir.glob(f"{recipe_id}.*")
            if previous.name != kept_name
        ]
        for previous in removed:
            previous.unlink(missing_ok=True)
        return removed

    def resolve(self, relative: str) -> Path:
        """Chemin d'un dessin enregistré ; lève ``part.unreadable`` hors de ``parts/``."""
        path = (self._data_dir / relative).resolve()
        if not path.is_relative_to(self._dir.resolve()):
            raise DinosoftError(ErrorCode.PART_UNREADABLE)
        return path
