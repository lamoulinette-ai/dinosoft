"""Lecture et écriture de modèles Pydantic dans des fichiers JSON."""

import os
import sys
import tempfile
from pathlib import Path
from typing import IO

from pydantic import BaseModel


def sync_file(stream: IO[bytes] | IO[str]) -> None:
    """Vide le tampon du fichier ouvert et le force sur le disque."""
    stream.flush()
    os.fsync(stream.fileno())


def sync_dir(directory: Path) -> None:
    """Force sur le disque les entrées du dossier ; sans effet sous Windows."""
    if sys.platform == "win32":
        return
    handle = os.open(directory, os.O_RDONLY)
    try:
        os.fsync(handle)
    finally:
        os.close(handle)


def replace_file(source: Path, target: Path) -> None:
    """Remplace ``target`` par ``source`` d'un seul coup, puis synchronise le dossier."""
    os.replace(source, target)
    sync_dir(target.parent)


def write_model(path: Path, model: BaseModel) -> None:
    """Écrit le modèle en JSON indenté dans un fichier temporaire du même dossier, synchronisé
    sur le disque, qui remplace ensuite le fichier final ; le temporaire est retiré en cas
    d'échec.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            stream.write(model.model_dump_json(indent=2))
            stream.write("\n")
            sync_file(stream)
        replace_file(Path(temporary), path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def read_model[M: BaseModel](path: Path, model: type[M]) -> M:
    """Lit un fichier JSON dans le modèle donné.

    Lève ``FileNotFoundError`` si le fichier manque et ``pydantic.ValidationError``
    s'il ne correspond pas au modèle.
    """
    return model.model_validate_json(path.read_bytes())
