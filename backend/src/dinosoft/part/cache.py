"""Géométries de pièce déjà lues, gardées en mémoire."""

import os
import threading
from collections import OrderedDict
from pathlib import Path

from dinosoft.cam.defaults import PartImportDefaults
from dinosoft.errors import DinosoftError, ErrorCode
from dinosoft.part.importer import read_part
from dinosoft.recipe.models import PartFileFormat, PartGeometry

type _Signature = tuple[int, int, int]

DEFAULT_MAX_ENTRIES = 16


def _signature(path: Path) -> _Signature:
    try:
        status = os.stat(path)
    except OSError as exc:
        raise DinosoftError(ErrorCode.PART_UNREADABLE) from exc
    return (status.st_mtime_ns, status.st_size, status.st_ino)


class GeometryCache:
    """Géométries indexées par chemin, valables tant que la date de modification, la taille
    et l'inode du fichier ne changent pas ; au-delà de ``max_entries``, la moins récemment
    utilisée est oubliée.
    """

    def __init__(self, max_entries: int = DEFAULT_MAX_ENTRIES) -> None:
        self._max_entries = max_entries
        self._entries: OrderedDict[Path, tuple[_Signature, PartGeometry]] = OrderedDict()
        self._lock = threading.Lock()

    def read(
        self, path: Path, file_format: PartFileFormat, defaults: PartImportDefaults
    ) -> PartGeometry:
        """Géométrie du fichier : celle gardée si le fichier n'a pas changé, sinon relue."""
        signature = _signature(path)
        with self._lock:
            entry = self._entries.get(path)
            if entry is not None and entry[0] == signature:
                self._entries.move_to_end(path)
                return entry[1]
        geometry = read_part(path, file_format, defaults)
        self._remember(path, signature, geometry)
        return geometry

    def store(self, path: Path, geometry: PartGeometry) -> None:
        """Garde la géométrie déjà lue d'un fichier qui vient d'être enregistré."""
        self._remember(path, _signature(path), geometry)

    def forget(self, path: Path) -> None:
        """Oublie la géométrie d'un fichier."""
        with self._lock:
            self._entries.pop(path, None)

    def _remember(self, path: Path, signature: _Signature, geometry: PartGeometry) -> None:
        with self._lock:
            self._entries[path] = (signature, geometry)
            self._entries.move_to_end(path)
            while len(self._entries) > self._max_entries:
                self._entries.popitem(last=False)
