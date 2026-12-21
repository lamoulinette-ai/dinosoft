"""Adaptateur ezdxf : lit un fichier DXF en contours exprimés en millimètres."""

from pathlib import Path

from ezdxf import path as dxf_path
from ezdxf.entities.dxfentity import DXFEntity
from ezdxf.entities.polyline import Polyline
from ezdxf.filemanagement import readfile

from dinosoft.part.geometry import SourceUnit, Vertex

SUPPORTED_ENTITIES = "LINE LWPOLYLINE POLYLINE ARC CIRCLE ELLIPSE SPLINE"
_UNITS: dict[int, tuple[SourceUnit, float]] = {1: ("in", 25.4), 4: ("mm", 1.0), 5: ("cm", 10.0)}
_DEFAULT_UNIT: tuple[SourceUnit, float] = ("mm", 1.0)


def _is_mesh(entity: DXFEntity) -> bool:
    return isinstance(entity, Polyline) and (entity.is_poly_face_mesh or entity.is_polygon_mesh)


def read_dxf(path: Path, tolerance_mm: float) -> tuple[list[list[Vertex]], SourceUnit]:
    """Lit les entités 2D de l'espace objet et renvoie leurs morceaux de contour et l'unité.

    L'unité vient de ``$INSUNITS`` (1 pouce, 4 mm, 5 cm ; sinon mm).
    """
    document = readfile(path)
    unit, scale = _UNITS.get(int(document.header.get("$INSUNITS", 0)), _DEFAULT_UNIT)
    pieces: list[list[Vertex]] = []
    for entity in document.modelspace().query(SUPPORTED_ENTITIES):
        if _is_mesh(entity):
            continue
        for sub_path in dxf_path.make_path(entity).sub_paths():
            pieces.append(
                [
                    (vertex.x * scale, vertex.y * scale)
                    for vertex in sub_path.flattening(distance=tolerance_mm / scale)
                ]
            )
    return pieces, unit
