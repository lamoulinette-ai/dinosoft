"""Adaptateur svgelements : lit un fichier SVG en contours exprimés en millimètres."""

import re
from pathlib import Path

import svgelements

from dinosoft.part.geometry import Vertex, flatten_curve
from dinosoft.recipe.models import SourceUnit

PIXELS_PER_INCH = 96.0
_MM_PER_PIXEL = 25.4 / PIXELS_PER_INCH
_UNIT_PATTERN = re.compile(r"[\d.]+\s*(mm|cm|in)\s*$", re.IGNORECASE)
_CURVES = (svgelements.Arc, svgelements.QuadraticBezier, svgelements.CubicBezier)


def _to_mm(point: svgelements.Point) -> Vertex:
    """Convertit un point SVG (px, Y vers le bas) en millimètres machine (Y vers l'arrière)."""
    return (float(point.x) * _MM_PER_PIXEL, -float(point.y) * _MM_PER_PIXEL)


def _source_unit(svg: svgelements.SVG) -> SourceUnit:
    width = svg.values.get("width")
    match = _UNIT_PATTERN.search(width) if isinstance(width, str) else None
    if match is None:
        return "px"
    unit = match.group(1).lower()
    if unit == "mm":
        return "mm"
    if unit == "cm":
        return "cm"
    return "in"


def _curve_points(curve: svgelements.Curve, tolerance_mm: float) -> list[Vertex]:
    def point_at(t: float) -> Vertex:
        return _to_mm(curve.point(t))

    return flatten_curve(point_at, tolerance_mm)


def _subpath_points(subpath: svgelements.Path, tolerance_mm: float) -> list[Vertex]:
    points: list[Vertex] = []
    for segment in subpath:
        if isinstance(segment, _CURVES):
            points.extend(_curve_points(segment, tolerance_mm))
        else:
            points.append(_to_mm(segment.end))
    return points


def read_svg(path: Path, tolerance_mm: float) -> tuple[list[list[Vertex]], SourceUnit]:
    """Lit les formes du SVG et renvoie leurs morceaux de contour et l'unité détectée.

    Les coordonnées passent de px (96 par pouce) en millimètres, axe Y retourné.
    """
    svg = svgelements.SVG.parse(str(path), ppi=PIXELS_PER_INCH)
    pieces: list[list[Vertex]] = []
    for element in svg.elements():
        if not isinstance(element, svgelements.Shape):
            continue
        shape_path = svgelements.Path(element)
        shape_path.reify()
        pieces.extend(
            _subpath_points(subpath, tolerance_mm) for subpath in shape_path.as_subpaths()
        )
    return pieces, _source_unit(svg)
