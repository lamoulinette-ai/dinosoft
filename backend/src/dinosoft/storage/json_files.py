"""Lecture et écriture de modèles Pydantic dans des fichiers JSON."""

import os
import tempfile
from pathlib import Path

from pydantic import BaseModel


def write_model(path: Path, model: BaseModel) -> None:
    """Écrit le modèle en JSON indenté.

    Le contenu passe par un fichier temporaire du même dossier, puis remplace le fichier
    final d'un seul coup : une coupure ne laisse jamais de fichier à moitié écrit.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            stream.write(model.model_dump_json(indent=2))
            stream.write("\n")
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def read_model[M: BaseModel](path: Path, model: type[M]) -> M:
    """Lit un fichier JSON dans le modèle donné.

    Lève ``FileNotFoundError`` si le fichier manque et ``pydantic.ValidationError``
    s'il ne correspond pas au modèle.
    """
    return model.model_validate_json(path.read_bytes())
