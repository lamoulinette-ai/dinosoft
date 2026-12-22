"""Import d'un dessin de pièce : format, taille du fichier, lecture en géométrie."""

import logging
import math
import os
from pathlib import Path
from typing import BinaryIO

from dinosoft.cam.defaults import PartImportDefaults
from dinosoft.errors import DinosoftError, ErrorCode
from dinosoft.part.dxf import read_dxf
from dinosoft.part.geometry import Vertex, build_geometry, join_pieces
from dinosoft.part.svg import read_svg
from dinosoft.recipe.models import PartFileFormat, PartGeometry
from dinosoft.telemetry import get_tracer

logger = logging.getLogger(__name__)
_tracer = get_tracer(__name__)

_FORMATS: dict[str, PartFileFormat] = {".svg": "svg", ".dxf": "dxf"}
_BYTES_PER_MB = 1024 * 1024
_CHUNK_BYTES = 1024 * 1024


def part_format(file_name: str) -> PartFileFormat:
    """Format du dessin d'après l'extension, sans tenir compte de la casse.

    Lève ``part.unsupported_format`` si ce n'est ni ``.svg`` ni ``.dxf``.
    """
    extension = os.path.splitext(file_name)[1].lower()
    if extension not in _FORMATS:
        raise DinosoftError(ErrorCode.PART_UNSUPPORTED_FORMAT, extension=extension)
    return _FORMATS[extension]


def max_file_bytes(defaults: PartImportDefaults) -> int:
    """Taille maximale acceptée d'un fichier de pièce, en octets."""
    return int(defaults.max_file_mb * _BYTES_PER_MB)


def check_file_size(size_bytes: int, defaults: PartImportDefaults) -> None:
    """Lève ``part.too_large`` si la taille dépasse ``part_import.max_file_mb``."""
    if size_bytes > max_file_bytes(defaults):
        raise DinosoftError(ErrorCode.PART_TOO_LARGE, max_mb=defaults.max_file_mb)


def copy_limited(source: BinaryIO, target: BinaryIO, defaults: PartImportDefaults) -> None:
    """Copie le flux par morceaux ; lève ``part.too_large`` dès que la limite est dépassée."""
    copied = 0
    while chunk := source.read(_CHUNK_BYTES):
        copied += len(chunk)
        check_file_size(copied, defaults)
        target.write(chunk)


def check_pieces(pieces: list[list[Vertex]], defaults: PartImportDefaults) -> None:
    """Lève ``part.too_complex`` au-delà de ``part_import.max_points`` points et
    ``part.unreadable`` pour une coordonnée non finie.
    """
    if sum(len(piece) for piece in pieces) > defaults.max_points:
        raise DinosoftError(ErrorCode.PART_TOO_COMPLEX, max_points=defaults.max_points)
    for piece in pieces:
        for x, y in piece:
            if not (math.isfinite(x) and math.isfinite(y)):
                raise DinosoftError(ErrorCode.PART_UNREADABLE)


def read_part(
    path: Path, file_format: PartFileFormat, defaults: PartImportDefaults
) -> PartGeometry:
    """Lit le dessin en géométrie normalisée, en millimètres.

    Toute erreur des bibliothèques de lecture devient ``part.unreadable`` ;
    ``part.empty`` signale un dessin sans contour exploitable et ``part.too_complex``
    un dessin de plus de ``part_import.max_points`` points.
    """
    tolerance = defaults.curve_tolerance_mm
    with _tracer.start_as_current_span("part.import") as span:
        span.set_attribute("dinosoft.format", file_format)
        try:
            if file_format == "svg":
                pieces, unit = read_svg(path, tolerance)
            else:
                pieces, unit = read_dxf(path, tolerance)
        except Exception as exc:
            logger.warning("Dessin de pièce illisible : %s", path, exc_info=True)
            raise DinosoftError(ErrorCode.PART_UNREADABLE) from exc
        span.set_attribute("dinosoft.points", sum(len(piece) for piece in pieces))
        check_pieces(pieces, defaults)
        outlines = join_pieces(pieces, tolerance)
        span.set_attribute("dinosoft.outlines", len(outlines))
        return build_geometry(outlines, unit)
