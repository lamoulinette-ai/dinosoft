"""Contours 2D de la pièce : découpage des courbes, raccordement, boîte englobante, rotation."""

import itertools
import math
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from typing import Literal

from dinosoft.errors import DinosoftError, ErrorCode
from dinosoft.recipe.models import BoundingBox, PartGeometry, Point, Polyline, SourceUnit

type Vertex = tuple[float, float]
type Rotation = Literal[0, 90, 180, 270]

_MIN_DEPTH = 3
_MAX_DEPTH = 16
_DUPLICATE_MM = 1e-9
_MIN_CLOSED_POINTS = 4


@dataclass(frozen=True)
class Outline:
    """Contour en millimètres ; fermé si son dernier point est son premier."""

    points: tuple[Vertex, ...]
    closed: bool


def _distance(a: Vertex, b: Vertex) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _distance_to_segment(point: Vertex, start: Vertex, end: Vertex) -> float:
    dx, dy = end[0] - start[0], end[1] - start[1]
    length_sq = dx * dx + dy * dy
    if length_sq == 0.0:
        return _distance(point, start)
    t = ((point[0] - start[0]) * dx + (point[1] - start[1]) * dy) / length_sq
    t = min(1.0, max(0.0, t))
    return _distance(point, (start[0] + t * dx, start[1] + t * dy))


def flatten_curve(point_at: Callable[[float], Vertex], tolerance: float) -> list[Vertex]:
    """Découpe une courbe paramétrée sur [0, 1] en points, sans le point de départ.

    Chaque intervalle est subdivisé tant que le milieu de la courbe s'écarte de la corde
    de plus de ``tolerance``.
    """
    points: list[Vertex] = []

    def subdivide(t0: float, p0: Vertex, t1: float, p1: Vertex, depth: int) -> None:
        tm = (t0 + t1) / 2
        pm = point_at(tm)
        if depth < _MAX_DEPTH and (
            depth < _MIN_DEPTH or _distance_to_segment(pm, p0, p1) > tolerance
        ):
            subdivide(t0, p0, tm, pm, depth + 1)
            subdivide(tm, pm, t1, p1, depth + 1)
        else:
            points.append(p1)

    subdivide(0.0, point_at(0.0), 1.0, point_at(1.0), 0)
    return points


def _without_duplicates(points: Iterable[Vertex]) -> list[Vertex]:
    kept: list[Vertex] = []
    for point in points:
        if not kept or _distance(kept[-1], point) > _DUPLICATE_MM:
            kept.append(point)
    return kept


def _closes(points: Sequence[Vertex], tolerance: float) -> bool:
    return len(points) >= _MIN_CLOSED_POINTS and _distance(points[0], points[-1]) <= tolerance


def _outline(points: list[Vertex], tolerance: float) -> Outline:
    if _closes(points, tolerance):
        return Outline(points=(*points[:-1], points[0]), closed=True)
    return Outline(points=tuple(points), closed=False)


type _Cell = tuple[int, int]
type _End = tuple[int, bool]
"""Extrémité d'un morceau : indice du morceau, vrai pour son dernier point."""


class _EndpointIndex:
    """Extrémités des morceaux ouverts, rangées sur une grille de pas ``tolerance``."""

    def __init__(self, pieces: Sequence[Sequence[Vertex]], tolerance: float) -> None:
        self._pieces = pieces
        self.tolerance = tolerance
        self._cells: dict[_Cell, list[_End]] = {}
        self.used = [False] * len(pieces)
        for index, piece in enumerate(pieces):
            self._cells.setdefault(self._cell(piece[0]), []).append((index, False))
            self._cells.setdefault(self._cell(piece[-1]), []).append((index, True))

    def _cell(self, point: Vertex) -> _Cell:
        return (math.floor(point[0] / self.tolerance), math.floor(point[1] / self.tolerance))

    def take(self, point: Vertex) -> _End | None:
        """Retire et renvoie l'extrémité libre la plus ancienne à ``tolerance`` de ``point``."""
        column, row = self._cell(point)
        best: _End | None = None
        for cell in itertools.product((column - 1, column, column + 1), (row - 1, row, row + 1)):
            for index, is_last in self._cells.get(cell, ()):
                if self.used[index] or (best is not None and index >= best[0]):
                    continue
                end = self._pieces[index][-1 if is_last else 0]
                if _distance(point, end) <= self.tolerance:
                    best = (index, is_last)
        if best is not None:
            self.used[best[0]] = True
        return best


def _grow(chain: list[Vertex], index: _EndpointIndex, pieces: Sequence[list[Vertex]]) -> None:
    """Prolonge ``chain`` par sa fin tant qu'un morceau s'y raccorde et qu'elle reste ouverte."""
    while not _closes(chain, index.tolerance):
        found = index.take(chain[-1])
        if found is None:
            return
        piece_index, is_last = found
        piece = pieces[piece_index]
        chain.extend(reversed(piece[:-1]) if is_last else piece[1:])


def join_pieces(pieces: Iterable[Sequence[Vertex]], tolerance: float) -> list[Outline]:
    """Relie les morceaux ouverts dont les extrémités coïncident à ``tolerance`` près.

    Chaque chaîne est prolongée par sa fin puis par son début. Un contour qui se referme
    est marqué fermé ; les morceaux de moins de deux points distincts sont écartés.
    """
    outlines: list[Outline] = []
    open_pieces: list[list[Vertex]] = []
    for piece in pieces:
        points = _without_duplicates(piece)
        if len(points) < 2:
            continue
        if _closes(points, tolerance):
            outlines.append(_outline(points, tolerance))
        else:
            open_pieces.append(points)
    index = _EndpointIndex(open_pieces, tolerance)
    for start, piece in enumerate(open_pieces):
        if index.used[start]:
            continue
        index.used[start] = True
        chain = list(piece)
        _grow(chain, index, open_pieces)
        chain.reverse()
        _grow(chain, index, open_pieces)
        chain.reverse()
        outlines.append(_outline(_without_duplicates(chain), tolerance))
    return outlines


def _bounding_box(points: Iterable[Vertex]) -> BoundingBox:
    xs, ys = zip(*points, strict=True)
    return BoundingBox(min_x=min(xs), min_y=min(ys), max_x=max(xs), max_y=max(ys))


def build_geometry(outlines: Sequence[Outline], source_unit: SourceUnit) -> PartGeometry:
    """Assemble la géométrie, ramenée à l'origine (coin avant gauche en 0, 0).

    Lève ``part.empty`` s'il n'y a aucun contour.
    """
    if not outlines:
        raise DinosoftError(ErrorCode.PART_EMPTY)
    box = _bounding_box(point for outline in outlines for point in outline.points)
    polylines = [
        Polyline(
            points=[Point(x=x - box.min_x, y=y - box.min_y) for x, y in outline.points],
            closed=outline.closed,
        )
        for outline in outlines
    ]
    return PartGeometry(
        polylines=polylines,
        bounding_box=BoundingBox(
            min_x=0.0, min_y=0.0, max_x=box.max_x - box.min_x, max_y=box.max_y - box.min_y
        ),
        source_unit=source_unit,
    )


_ROTATIONS: dict[Rotation, Callable[[float, float], Vertex]] = {
    0: lambda x, y: (x, y),
    90: lambda x, y: (-y, x),
    180: lambda x, y: (-x, -y),
    270: lambda x, y: (y, -x),
}


def rotate_geometry(geometry: PartGeometry, rotation: Rotation) -> PartGeometry:
    """Tourne la géométrie dans le sens trigonométrique, puis la ramène à l'origine."""
    turn = _ROTATIONS[rotation]
    outlines = [
        Outline(points=tuple(turn(p.x, p.y) for p in polyline.points), closed=polyline.closed)
        for polyline in geometry.polylines
    ]
    return build_geometry(outlines, geometry.source_unit)
