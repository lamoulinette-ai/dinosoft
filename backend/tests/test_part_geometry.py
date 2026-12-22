import itertools
import math
import time

import pytest

from dinosoft.cam.defaults import PartImportDefaults
from dinosoft.errors import DinosoftError, ErrorCode
from dinosoft.part.geometry import (
    Outline,
    Rotation,
    build_geometry,
    flatten_curve,
    join_pieces,
    rotate_geometry,
)
from dinosoft.part.placement import centered_placement, check_part_fits, effective_placement
from dinosoft.recipe.models import PartGeometry, PartPlacement, Stock

DEFAULTS = PartImportDefaults(
    curve_tolerance_mm=0.05,
    min_margin_mm=2.0,
    max_file_mb=10,
    upload_overhead_kb=64,
    max_points=100_000,
    max_file_name_chars=255,
)
RECTANGLE = ((0.0, 0.0), (100.0, 0.0), (100.0, 50.0), (0.0, 50.0), (0.0, 0.0))


def _rectangle(offset_x: float = 0.0, offset_y: float = 0.0) -> PartGeometry:
    points = tuple((x + offset_x, y + offset_y) for x, y in RECTANGLE)
    return build_geometry([Outline(points=points, closed=True)], "mm")


def _stock(x: float, y: float) -> Stock:
    return Stock(x=x, y=y, z=10, material_id="wood.pine")


def test_flattened_arc_stays_within_tolerance() -> None:
    radius, tolerance = 30.0, 0.05

    def half_circle(t: float) -> tuple[float, float]:
        return (radius * math.cos(math.pi * t), radius * math.sin(math.pi * t))

    points = [half_circle(0.0), *flatten_curve(half_circle, tolerance)]
    assert points[-1] == pytest.approx((-radius, 0.0))
    for (x0, y0), (x1, y1) in itertools.pairwise(points):
        assert radius - math.hypot((x0 + x1) / 2, (y0 + y1) / 2) <= tolerance
    assert len(points) < 64


def test_closed_curve_is_flattened_from_start_to_start() -> None:
    def circle(t: float) -> tuple[float, float]:
        return (10 * math.cos(2 * math.pi * t), 10 * math.sin(2 * math.pi * t))

    points = flatten_curve(circle, 0.05)
    assert points[-1] == pytest.approx((10.0, 0.0))
    assert len(points) > 16


def test_degenerate_curve_stays_on_its_point() -> None:
    assert set(flatten_curve(lambda _: (1.0, 1.0), 0.05)) == {(1.0, 1.0)}


def test_flattened_line_keeps_the_minimum_subdivision() -> None:
    points = flatten_curve(lambda t: (10 * t, 0.0), 0.05)
    assert len(points) == 8
    assert points[-1] == (10.0, 0.0)


def test_open_pieces_are_joined_in_any_order_and_direction() -> None:
    pieces = [
        [(100.0, 50.0), (0.0, 50.0)],
        [(100.0, 0.0), (100.0, 50.0)],
        [(0.0, 0.0), (0.0, 50.0)],
        [(100.0, 0.0), (0.0, 0.0)],
    ]
    outlines = join_pieces(pieces, 0.05)
    assert len(outlines) == 1
    assert outlines[0].closed
    assert outlines[0].points[0] == outlines[0].points[-1]
    assert len(outlines[0].points) == 5


def test_pieces_join_at_the_start_of_the_chain() -> None:
    outlines = join_pieces([[(10.0, 0.0), (20.0, 0.0)], [(10.0, 0.0), (0.0, 0.0)]], 0.05)
    assert outlines == [Outline(points=((0.0, 0.0), (10.0, 0.0), (20.0, 0.0)), closed=False)]
    outlines = join_pieces([[(10.0, 0.0), (20.0, 0.0)], [(0.0, 0.0), (10.0, 0.02)]], 0.05)
    assert outlines[0].points[0] == (0.0, 0.0)
    assert not outlines[0].closed


def test_nearly_closed_piece_is_closed_and_degenerate_ones_dropped() -> None:
    almost = [(0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.01, 0.01)]
    outlines = join_pieces([almost, [(5.0, 5.0)], [(1.0, 1.0), (1.0, 1.0)]], 0.05)
    assert outlines == [
        Outline(points=((0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 0.0)), closed=True)
    ]


def test_far_pieces_stay_apart() -> None:
    outlines = join_pieces([[(0.0, 0.0), (1.0, 0.0)], [(5.0, 0.0), (6.0, 0.0)]], 0.05)
    assert [outline.closed for outline in outlines] == [False, False]


def test_geometry_is_moved_to_the_origin() -> None:
    geometry = _rectangle(-30.0, 12.5)
    box = geometry.bounding_box
    assert (box.min_x, box.min_y, box.max_x, box.max_y) == (0, 0, 100, 50)
    assert geometry.polylines[0].points[0].model_dump() == {"x": 0, "y": 0}


def test_no_outline_is_an_empty_part() -> None:
    with pytest.raises(DinosoftError) as caught:
        build_geometry([], "mm")
    assert caught.value.code is ErrorCode.PART_EMPTY


@pytest.mark.parametrize(
    ("rotation", "size"), [(0, (100, 50)), (90, (50, 100)), (180, (100, 50)), (270, (50, 100))]
)
def test_rotation_swaps_width_and_length_at_90(
    rotation: Rotation, size: tuple[float, float]
) -> None:
    rotated = rotate_geometry(_rectangle(), rotation)
    box = rotated.bounding_box
    assert (box.min_x, box.min_y) == (0, 0)
    assert (box.max_x, box.max_y) == size


def test_rotation_by_90_turns_counterclockwise() -> None:
    marker = build_geometry(
        [Outline(points=((0.0, 0.0), (100.0, 0.0), (100.0, 10.0)), closed=False)], "mm"
    )
    points = [(p.x, p.y) for p in rotate_geometry(marker, 90).polylines[0].points]
    assert points == [(10, 0), (10, 100), (0, 100)]


def test_part_is_centred_on_the_stock() -> None:
    placement = centered_placement(_rectangle(), _stock(300, 200))
    assert placement == PartPlacement(offset_x_mm=100, offset_y_mm=75)


def test_effective_placement_needs_a_stock() -> None:
    chosen = PartPlacement(offset_x_mm=5, offset_y_mm=5)
    assert effective_placement(_rectangle(), chosen, None) is None
    assert effective_placement(_rectangle(), chosen, _stock(300, 200)) is chosen
    assert effective_placement(_rectangle(), None, _stock(300, 200)) == PartPlacement(
        offset_x_mm=100, offset_y_mm=75
    )


@pytest.mark.parametrize(
    ("placement", "stock", "params"),
    [
        (None, (100, 200), {"axis": "x", "excess_mm": 2}),
        (None, (300, 51), {"axis": "y", "excess_mm": 1.5}),
        (
            PartPlacement(offset_x_mm=250, offset_y_mm=10),
            (300, 200),
            {"axis": "x", "excess_mm": 52},
        ),
        (
            PartPlacement(offset_x_mm=0.3, offset_y_mm=10, margin_mm=0.4),
            (300, 200),
            {"axis": "x", "excess_mm": 0.1},
        ),
        (
            PartPlacement(offset_x_mm=10, offset_y_mm=-1.5, margin_mm=0),
            (300, 200),
            {"axis": "y", "excess_mm": 1.5},
        ),
        (
            PartPlacement(offset_x_mm=5, offset_y_mm=5, rotation_deg=90),
            (300, 100),
            {"axis": "y", "excess_mm": 7},
        ),
    ],
)
def test_part_outside_the_stock_reports_axis_and_excess(
    placement: PartPlacement | None, stock: tuple[float, float], params: dict[str, object]
) -> None:
    with pytest.raises(DinosoftError) as caught:
        check_part_fits(_rectangle(), placement, _stock(*stock), DEFAULTS)
    assert caught.value.code is ErrorCode.PART_EXCEEDS_STOCK
    assert caught.value.params == params


def test_part_exactly_at_the_margin_fits() -> None:
    check_part_fits(_rectangle(), None, _stock(104, 54), DEFAULTS)
    placement = PartPlacement(offset_x_mm=2, offset_y_mm=2, rotation_deg=270)
    check_part_fits(_rectangle(), placement, _stock(54, 104), DEFAULTS)


def test_ends_on_both_sides_of_a_grid_line_are_joined() -> None:
    pieces = [
        [(-10.0, 0.0), (0.0499, -0.001)],
        [(5.0, 5.0), (0.0501, 0.0001)],
        [(5.0, 5.0), (8.0, 9.0)],
    ]
    outlines = join_pieces(pieces, 0.05)
    assert len(outlines) == 1
    assert outlines[0].points[0] == (-10.0, 0.0)
    assert outlines[0].points[-1] == (8.0, 9.0)


def test_join_order_follows_the_pieces_when_several_ends_match() -> None:
    pieces = [[(0.0, 0.0), (1.0, 0.0)], [(1.0, 0.0), (1.0, 5.0)], [(1.0, 0.0), (1.0, -5.0)]]
    outlines = join_pieces(pieces, 0.05)
    assert outlines[0].points == ((0.0, 0.0), (1.0, 0.0), (1.0, 5.0))
    assert outlines[1].points == ((1.0, 0.0), (1.0, -5.0))


def test_many_separate_segments_are_joined_in_linear_time() -> None:
    pieces = [
        [(float(i % 100) * 3, float(i // 100) * 3), (i % 100 * 3 + 1.0, i // 100 * 3 + 1.0)]
        for i in range(8000)
    ]
    started = time.perf_counter()
    outlines = join_pieces(pieces, 0.05)
    assert time.perf_counter() - started < 1.0
    assert len(outlines) == 8000
