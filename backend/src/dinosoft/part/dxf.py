"""Adaptateur ezdxf : lit un fichier DXF en contours exprimés en millimètres."""

from pathlib import Path

from ezdxf import path as dxf_path
from ezdxf.disassemble import recursive_decompose
from ezdxf.entities.dxfentity import DXFEntity
from ezdxf.entities.polyline import Polyline
from ezdxf.enums import InsertUnits
from ezdxf.filemanagement import readfile
from ezdxf.units import conversion_factor

from dinosoft.part.geometry import Vertex
from dinosoft.recipe.models import SourceUnit

SUPPORTED_ENTITIES = frozenset(
    {"LINE", "LWPOLYLINE", "POLYLINE", "ARC", "CIRCLE", "ELLIPSE", "SPLINE"}
)
_UNITLESS = 0
_UNIT_NAMES: dict[InsertUnits, SourceUnit] = {
    InsertUnits.Inches: "in",
    InsertUnits.Feet: "ft",
    InsertUnits.Miles: "mi",
    InsertUnits.Millimeters: "mm",
    InsertUnits.Centimeters: "cm",
    InsertUnits.Meters: "m",
    InsertUnits.Kilometers: "km",
    InsertUnits.Microinches: "uin",
    InsertUnits.Mils: "mil",
    InsertUnits.Yards: "yd",
    InsertUnits.Angstroms: "angstrom",
    InsertUnits.Nanometers: "nm",
    InsertUnits.Microns: "um",
    InsertUnits.Decimeters: "dm",
    InsertUnits.Decameters: "dam",
    InsertUnits.Hectometers: "hm",
    InsertUnits.Gigameters: "gm",
    InsertUnits.AstronomicalUnits: "au",
    InsertUnits.Lightyears: "ly",
    InsertUnits.Parsecs: "pc",
    InsertUnits.USSurveyFeet: "us_ft",
    InsertUnits.USSurveyInch: "us_in",
    InsertUnits.USSurveyYard: "us_yd",
    InsertUnits.USSurveyMile: "us_mi",
}
_US_SURVEY_FOOT_MM = 1200 / 3937 * 1000
_MM_FACTORS_MISSING_FROM_EZDXF: dict[InsertUnits, float] = {
    InsertUnits.Microinches: 25.4e-6,
    InsertUnits.Mils: 25.4e-3,
    InsertUnits.USSurveyFeet: _US_SURVEY_FOOT_MM,
    InsertUnits.USSurveyInch: _US_SURVEY_FOOT_MM / 12,
    InsertUnits.USSurveyYard: _US_SURVEY_FOOT_MM * 3,
    InsertUnits.USSurveyMile: _US_SURVEY_FOOT_MM * 5280,
}


def _is_mesh(entity: DXFEntity) -> bool:
    return isinstance(entity, Polyline) and (entity.is_poly_face_mesh or entity.is_polygon_mesh)


def dxf_unit(insunits: int) -> tuple[SourceUnit, float]:
    """Unité d'un code ``$INSUNITS`` et son facteur vers le millimètre ; 0 : millimètre.

    Lève ``ValueError`` pour un code inconnu.
    """
    if insunits == _UNITLESS:
        return "mm", 1.0
    unit = InsertUnits(insunits)
    if unit in _MM_FACTORS_MISSING_FROM_EZDXF:
        return _UNIT_NAMES[unit], _MM_FACTORS_MISSING_FROM_EZDXF[unit]
    return _UNIT_NAMES[unit], conversion_factor(unit, InsertUnits.Millimeters)


def read_dxf(path: Path, tolerance_mm: float) -> tuple[list[list[Vertex]], SourceUnit]:
    """Lit les entités 2D de l'espace objet, blocs (``INSERT``) éclatés, et renvoie leurs
    morceaux de contour et l'unité de ``$INSUNITS`` (millimètre s'il manque ou vaut 0).
    """
    document = readfile(path)
    unit, scale = dxf_unit(int(document.header.get("$INSUNITS", _UNITLESS)))
    pieces: list[list[Vertex]] = []
    for entity in recursive_decompose(document.modelspace()):
        if entity.dxftype() not in SUPPORTED_ENTITIES or _is_mesh(entity):
            continue
        for sub_path in dxf_path.make_path(entity).sub_paths():
            pieces.append(
                [
                    (vertex.x * scale, vertex.y * scale)
                    for vertex in sub_path.flattening(distance=tolerance_mm / scale)
                ]
            )
    return pieces, unit
