import io
import itertools
import math
from pathlib import Path

import ezdxf
import pytest

from dinosoft.cam.defaults import MachiningDefaults, PartImportDefaults
from dinosoft.errors import DinosoftError, ErrorCode
from dinosoft.part.dxf import dxf_unit
from dinosoft.part.importer import (
    check_file_size,
    check_pieces,
    copy_limited,
    max_file_bytes,
    part_format,
    read_part,
)
from dinosoft.recipe.models import PartGeometry
from drawings import (
    INSUNITS_INCH,
    INSUNITS_MM,
    SVG_CURVES,
    SVG_MM,
    SVG_PX,
    SVG_WITHOUT_SHAPE,
    truncated,
    write_dxf,
    write_dxf_pieces,
    write_svg,
)

TOLERANCE_MM = 0.05


@pytest.fixture
def defaults(machining: MachiningDefaults) -> PartImportDefaults:
    return machining.part_import


def _reference_path(tmp_path: Path, kind: str) -> Path:
    if kind == "svg-mm":
        return write_svg(tmp_path, SVG_MM)
    if kind == "svg-px":
        return write_svg(tmp_path, SVG_PX)
    if kind == "dxf-mm":
        return write_dxf(tmp_path, INSUNITS_MM)
    return write_dxf(tmp_path, INSUNITS_INCH, scale=1 / 25.4)


def _assert_reference_box(geometry: PartGeometry) -> None:
    box = geometry.bounding_box
    assert (box.min_x, box.min_y) == (0, 0)
    assert box.max_x == pytest.approx(100, abs=TOLERANCE_MM)
    assert box.max_y == pytest.approx(50, abs=TOLERANCE_MM)


@pytest.mark.parametrize(
    ("kind", "file_format", "unit"),
    [
        ("svg-mm", "svg", "mm"),
        ("svg-px", "svg", "px"),
        ("dxf-mm", "dxf", "mm"),
        ("dxf-in", "dxf", "in"),
    ],
)
def test_reference_part_has_the_same_box_in_every_format(
    tmp_path: Path, defaults: PartImportDefaults, kind: str, file_format: str, unit: str
) -> None:
    path = _reference_path(tmp_path, kind)
    geometry = read_part(path, "svg" if file_format == "svg" else "dxf", defaults)
    _assert_reference_box(geometry)
    assert geometry.source_unit == unit
    assert sum(polyline.closed for polyline in geometry.polylines) >= 2


def test_hole_is_flattened_within_tolerance(tmp_path: Path, defaults: PartImportDefaults) -> None:
    geometry = read_part(write_dxf(tmp_path, INSUNITS_MM), "dxf", defaults)
    hole = next(p for p in geometry.polylines if p.closed and len(p.points) > 5)
    assert hole.points[0] == hole.points[-1]
    for start, end in itertools.pairwise(hole.points):
        middle = ((start.x + end.x) / 2, (start.y + end.y) / 2)
        sagitta = 10 - math.hypot(middle[0] - 50, middle[1] - 25)
        assert sagitta <= TOLERANCE_MM + 1e-9


def test_svg_top_of_the_drawing_is_the_back_of_the_machine(
    tmp_path: Path, defaults: PartImportDefaults
) -> None:
    geometry = read_part(write_svg(tmp_path, SVG_MM), "svg", defaults)
    mark = next(p for p in geometry.polylines if not p.closed)
    assert [(round(p.x, 3), round(p.y, 3)) for p in mark.points] == [(10, 45), (20, 45)]


@pytest.mark.parametrize(
    ("width", "unit"), [("10cm", "cm"), ("3.937008in", "in"), ("100MM", "mm"), ("378", "px")]
)
def test_svg_unit_comes_from_the_root_width(
    tmp_path: Path, defaults: PartImportDefaults, width: str, unit: str
) -> None:
    text = SVG_MM.replace('width="100mm"', f'width="{width}"').replace('height="50mm"', "")
    geometry = read_part(write_svg(tmp_path, text), "svg", defaults)
    assert geometry.source_unit == unit


def test_svg_curves_and_transforms_are_followed(
    tmp_path: Path, defaults: PartImportDefaults
) -> None:
    geometry = read_part(write_svg(tmp_path, SVG_CURVES), "svg", defaults)
    assert len(geometry.polylines) == 1
    assert not geometry.polylines[0].closed
    assert geometry.bounding_box.max_x == pytest.approx(50, abs=1e-3)
    assert len(geometry.polylines[0].points) > 10


def test_dxf_open_pieces_are_joined_and_meshes_ignored(
    tmp_path: Path, defaults: PartImportDefaults
) -> None:
    geometry = read_part(write_dxf_pieces(tmp_path), "dxf", defaults)
    closed = [p for p in geometry.polylines if p.closed]
    assert len(closed) == 2
    assert len(geometry.polylines) == 4
    box = geometry.bounding_box
    assert box.max_x == pytest.approx(80, abs=1e-6)
    assert box.max_y == pytest.approx(80, abs=1e-6)


def test_dxf_without_units_is_read_in_millimetres(
    tmp_path: Path, defaults: PartImportDefaults
) -> None:
    geometry = read_part(write_dxf(tmp_path, None), "dxf", defaults)
    _assert_reference_box(geometry)
    assert geometry.source_unit == "mm"


def test_drawing_without_shape_is_empty(tmp_path: Path, defaults: PartImportDefaults) -> None:
    with pytest.raises(DinosoftError) as caught:
        read_part(write_svg(tmp_path, SVG_WITHOUT_SHAPE), "svg", defaults)
    assert caught.value.code is ErrorCode.PART_EMPTY


@pytest.mark.parametrize("kind", ["svg-mm", "dxf-mm"])
def test_truncated_drawing_is_unreadable(
    tmp_path: Path, defaults: PartImportDefaults, kind: str
) -> None:
    path = truncated(_reference_path(tmp_path, kind))
    with pytest.raises(DinosoftError) as caught:
        read_part(path, "svg" if kind.startswith("svg") else "dxf", defaults)
    assert caught.value.code is ErrorCode.PART_UNREADABLE


def test_svg_given_as_dxf_is_unreadable(tmp_path: Path, defaults: PartImportDefaults) -> None:
    with pytest.raises(DinosoftError) as caught:
        read_part(write_svg(tmp_path, SVG_MM), "dxf", defaults)
    assert caught.value.code is ErrorCode.PART_UNREADABLE


@pytest.mark.parametrize(
    ("name", "expected"), [("a.svg", "svg"), ("PIECE.SVG", "svg"), ("plan.v2.DxF", "dxf")]
)
def test_part_format_ignores_case(name: str, expected: str) -> None:
    assert part_format(name) == expected


@pytest.mark.parametrize(("name", "extension"), [("photo.PNG", ".png"), ("sans-extension", "")])
def test_part_format_refuses_other_extensions(name: str, extension: str) -> None:
    with pytest.raises(DinosoftError) as caught:
        part_format(name)
    assert caught.value.code is ErrorCode.PART_UNSUPPORTED_FORMAT
    assert caught.value.params == {"extension": extension}


def test_copy_stops_as_soon_as_the_limit_is_passed() -> None:
    defaults = PartImportDefaults(
        curve_tolerance_mm=0.05,
        min_margin_mm=2,
        max_file_mb=1,
        upload_overhead_kb=64,
        max_points=100_000,
        max_file_name_chars=255,
    )
    limit = max_file_bytes(defaults)
    assert limit == 1024 * 1024
    target = io.BytesIO()
    copy_limited(io.BytesIO(b"x" * limit), target, defaults)
    assert len(target.getvalue()) == limit
    with pytest.raises(DinosoftError) as caught:
        copy_limited(io.BytesIO(b"x" * (3 * limit)), io.BytesIO(), defaults)
    assert caught.value.code is ErrorCode.PART_TOO_LARGE
    assert caught.value.params == {"max_mb": 1}
    check_file_size(limit, defaults)


def test_xml_that_is_not_an_svg_is_unreadable(tmp_path: Path, defaults: PartImportDefaults) -> None:
    with pytest.raises(DinosoftError) as caught:
        read_part(write_svg(tmp_path, "<dessin><rect/></dessin>"), "svg", defaults)
    assert caught.value.code is ErrorCode.PART_UNREADABLE


@pytest.mark.parametrize(
    ("insunits", "mm_per_unit", "unit"),
    [(6, 1000.0, "m"), (2, 304.8, "ft"), (14, 100.0, "dm"), (9, 0.0254, "mil")],
)
def test_dxf_units_are_converted_to_millimetres(
    tmp_path: Path, defaults: PartImportDefaults, insunits: int, mm_per_unit: float, unit: str
) -> None:
    geometry = read_part(write_dxf(tmp_path, insunits, scale=1 / mm_per_unit), "dxf", defaults)
    _assert_reference_box(geometry)
    assert geometry.source_unit == unit


def test_dxf_unit_table() -> None:
    assert dxf_unit(0) == ("mm", 1.0)
    assert dxf_unit(21)[1] == pytest.approx(304.8006096)
    with pytest.raises(ValueError, match="99"):
        dxf_unit(99)


def test_dxf_with_an_unknown_unit_is_unreadable(
    tmp_path: Path, defaults: PartImportDefaults
) -> None:
    with pytest.raises(DinosoftError) as caught:
        read_part(write_dxf(tmp_path, 99), "dxf", defaults)
    assert caught.value.code is ErrorCode.PART_UNREADABLE


def test_dxf_blocks_are_exploded_with_their_placement(
    tmp_path: Path, defaults: PartImportDefaults
) -> None:
    document = ezdxf.new()
    document.header["$INSUNITS"] = INSUNITS_MM
    document.blocks.new("HOLE").add_circle((0, 0), 5)
    pair = document.blocks.new("PAIR")
    pair.add_blockref("HOLE", (0, 0))
    pair.add_blockref("HOLE", (20, 0), dxfattribs={"xscale": 2, "yscale": 2})
    modelspace = document.modelspace()
    modelspace.add_lwpolyline([(0, 0), (180, 0), (180, 120), (0, 120)], close=True)
    modelspace.add_blockref("PAIR", (50, 50), dxfattribs={"rotation": 90})
    path = tmp_path / "blocks.dxf"
    document.saveas(path)

    geometry = read_part(path, "dxf", defaults)
    assert len(geometry.polylines) == 3
    assert geometry.bounding_box.max_x == pytest.approx(180, abs=1e-6)
    assert geometry.bounding_box.max_y == pytest.approx(120, abs=1e-6)
    holes = sorted(
        (
            (min(p.x for p in pl.points) + max(p.x for p in pl.points)) / 2,
            (min(p.y for p in pl.points) + max(p.y for p in pl.points)) / 2,
            (max(p.x for p in pl.points) - min(p.x for p in pl.points)) / 2,
        )
        for pl in geometry.polylines[1:]
    )
    assert holes[0] == pytest.approx((50, 50, 5), abs=TOLERANCE_MM)
    assert holes[1] == pytest.approx((50, 70, 10), abs=TOLERANCE_MM)


def test_drawing_with_too_many_points_is_too_complex(
    tmp_path: Path, defaults: PartImportDefaults
) -> None:
    few = defaults.model_copy(update={"max_points": 10})
    with pytest.raises(DinosoftError) as caught:
        read_part(write_svg(tmp_path, SVG_MM), "svg", few)
    assert caught.value.code is ErrorCode.PART_TOO_COMPLEX
    assert caught.value.params == {"max_points": 10}


def test_non_finite_coordinates_are_unreadable(defaults: PartImportDefaults) -> None:
    with pytest.raises(DinosoftError) as caught:
        check_pieces([[(0.0, 0.0), (math.inf, 1.0)]], defaults)
    assert caught.value.code is ErrorCode.PART_UNREADABLE
