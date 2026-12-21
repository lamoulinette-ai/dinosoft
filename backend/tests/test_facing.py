import pytest

from dinosoft.cam.facing import FacingRequest, facing_moves, facing_program
from dinosoft.cam.feeds import CuttingParams
from dinosoft.errors import DinosoftError, ErrorCode
from dinosoft.machine.fake import FakeGrblTransport
from dinosoft.machine.grbl import GrblFamilyDriver
from dinosoft.recipe.models import Stock, Tool

PARAMS = CuttingParams(
    spindle_rpm=18000,
    feed_mm_per_min=1500,
    plunge_mm_per_min=400,
    depth_per_pass_mm=0.6,
    manual_spindle=False,
)


def test_facing_covers_stock_in_several_passes(pine_block: Stock, flat_6mm: Tool) -> None:
    moves = facing_moves(pine_block, flat_6mm, FacingRequest(depth_mm=1.0), PARAMS)
    plunges = [m.z for m in moves if m.kind == "plunge"]
    assert plunges == [-0.6, -1.0]
    xs = [m.x for m in moves if m.x is not None]
    ys = [m.y for m in moves if m.y is not None]
    assert min(xs) < 0 < pine_block.x < max(xs)
    assert min(ys) < 0 < pine_block.y < max(ys)


def test_program_starts_safe_and_ends_spindle_off(pine_block: Stock, flat_6mm: Tool) -> None:
    program = facing_program(pine_block, flat_6mm, FacingRequest(depth_mm=0.5), PARAMS)
    assert program[1] == "G21 G90 G17 G94"
    assert program[2].startswith("G0 Z")
    assert program[3] == "M3 S18000"
    assert program[-2:] == ["M5", "M30"]


def test_program_runs_on_fake_controller(pine_block: Stock, flat_6mm: Tool) -> None:
    fake = FakeGrblTransport()
    driver = GrblFamilyDriver(fake, timeout_s=0.1)
    driver.connect()
    driver.stream(facing_program(pine_block, flat_6mm, FacingRequest(depth_mm=0.5), PARAMS))
    assert fake.position.z == 5.0


@pytest.mark.parametrize(
    ("stock", "depth", "code"),
    [
        (Stock(x=200, y=100, z=2, material_id="wood.pine"), 2.0, ErrorCode.DEPTH_INVALID),
        (Stock(x=4, y=100, z=20, material_id="wood.pine"), 0.5, ErrorCode.STOCK_TOO_SMALL),
    ],
)
def test_invalid_facing(stock: Stock, depth: float, code: ErrorCode, flat_6mm: Tool) -> None:
    with pytest.raises(DinosoftError) as info:
        facing_moves(stock, flat_6mm, FacingRequest(depth_mm=depth), PARAMS)
    assert info.value.code is code
