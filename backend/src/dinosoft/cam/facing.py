"""Surfaçage du dessus du brut (étape Préparation) : balayage en aller-retour."""

import math

from pydantic import BaseModel, ConfigDict, Field

from dinosoft.cam.defaults import MachiningDefaults
from dinosoft.cam.feeds import CuttingParams
from dinosoft.cam.gcode import Move, to_grbl_gcode
from dinosoft.errors import DinosoftError, ErrorCode
from dinosoft.recipe.models import Stock, Tool
from dinosoft.telemetry import get_tracer

_tracer = get_tracer(__name__)


class FacingRequest(BaseModel):
    """Paramètres du surfaçage. Zéro de travail : coin avant gauche, dessus du brut."""

    model_config = ConfigDict(frozen=True, allow_inf_nan=False)

    depth_mm: float = Field(gt=0.0, le=10.0)
    stepover_ratio: float | None = Field(default=None, gt=0.05, le=0.9)
    overhang_ratio: float | None = Field(default=None, ge=0.0, le=1.0)
    """Débord de l'outil au-delà du brut, en fraction de diamètre."""
    safe_z_mm: float | None = Field(default=None, gt=0.0)


def facing_moves(
    stock: Stock,
    tool: Tool,
    request: FacingRequest,
    params: CuttingParams,
    defaults: MachiningDefaults,
) -> list[Move]:
    """Calcule les trajectoires de surfaçage, passe par passe."""
    if request.depth_mm >= stock.z:
        raise DinosoftError(ErrorCode.DEPTH_INVALID, depth=request.depth_mm, stock_z=stock.z)
    if tool.diameter > min(stock.x, stock.y):
        raise DinosoftError(ErrorCode.STOCK_TOO_SMALL, tool=tool.diameter)

    overhang_ratio = request.overhang_ratio
    if overhang_ratio is None:
        overhang_ratio = defaults.facing.overhang_ratio
    stepover_ratio = request.stepover_ratio or defaults.facing.stepover_ratio
    safe_z = request.safe_z_mm or defaults.facing.safe_z_mm
    overhang = tool.diameter * overhang_ratio
    x_min, x_max = -overhang, stock.x + overhang
    y_min, y_max = -overhang, stock.y + overhang
    stepover = tool.diameter * stepover_ratio
    rows = math.ceil((y_max - y_min) / stepover) + 1
    passes = math.ceil(request.depth_mm / params.depth_per_pass_mm)

    moves: list[Move] = []
    for index in range(1, passes + 1):
        z = -min(index * params.depth_per_pass_mm, request.depth_mm)
        moves.append(Move(kind="rapid", z=safe_z))
        moves.append(Move(kind="rapid", x=x_min, y=y_min))
        moves.append(Move(kind="plunge", z=z))
        for row in range(rows):
            y = min(y_min + row * stepover, y_max)
            x_end = x_max if row % 2 == 0 else x_min
            if row > 0:
                moves.append(Move(kind="feed", y=y))
            moves.append(Move(kind="feed", x=x_end))
    return moves


def facing_program(
    stock: Stock,
    tool: Tool,
    request: FacingRequest,
    params: CuttingParams,
    defaults: MachiningDefaults,
) -> list[str]:
    """Programme G-code complet du surfaçage."""
    with _tracer.start_as_current_span("cam.facing") as span:
        moves = facing_moves(stock, tool, request, params, defaults)
        span.set_attribute("dinosoft.moves", len(moves))
        return to_grbl_gcode(
            moves,
            spindle_rpm=params.spindle_rpm,
            feed_mm_per_min=params.feed_mm_per_min,
            plunge_mm_per_min=params.plunge_mm_per_min,
            safe_z=request.safe_z_mm or defaults.facing.safe_z_mm,
            spindle_warmup_s=defaults.spindle.warmup_s,
            program_name="facing",
        )
