"""Surfaçage du dessus du brut (étape Préparation) : balayage en aller-retour."""

import math

from pydantic import BaseModel, ConfigDict, Field

from dinosoft.cam.feeds import CuttingParams
from dinosoft.cam.gcode import Move, to_grbl_gcode
from dinosoft.errors import DinosoftError, ErrorCode
from dinosoft.recipe.models import Stock, Tool
from dinosoft.telemetry import get_tracer

_tracer = get_tracer(__name__)


class FacingRequest(BaseModel):
    """Paramètres du surfaçage. Zéro de travail : coin avant gauche, dessus du brut."""

    model_config = ConfigDict(frozen=True)

    depth_mm: float = Field(gt=0.0, le=10.0)
    stepover_ratio: float = Field(default=0.4, gt=0.05, le=0.9)
    overhang_ratio: float = Field(default=0.5, ge=0.0, le=1.0)
    """Débord de l'outil au-delà du brut, en fraction de diamètre."""
    safe_z_mm: float = Field(default=5.0, gt=0.0)


def facing_moves(
    stock: Stock, tool: Tool, request: FacingRequest, params: CuttingParams
) -> list[Move]:
    """Calcule les trajectoires de surfaçage, passe par passe."""
    if request.depth_mm >= stock.z:
        raise DinosoftError(ErrorCode.DEPTH_INVALID, depth=request.depth_mm, stock_z=stock.z)
    if tool.diameter > min(stock.x, stock.y):
        raise DinosoftError(ErrorCode.STOCK_TOO_SMALL, tool=tool.diameter)

    overhang = tool.diameter * request.overhang_ratio
    x_min, x_max = -overhang, stock.x + overhang
    y_min, y_max = -overhang, stock.y + overhang
    stepover = tool.diameter * request.stepover_ratio
    rows = math.ceil((y_max - y_min) / stepover) + 1
    passes = math.ceil(request.depth_mm / params.depth_per_pass_mm)

    moves: list[Move] = []
    for index in range(1, passes + 1):
        z = -min(index * params.depth_per_pass_mm, request.depth_mm)
        moves.append(Move(kind="rapid", z=request.safe_z_mm))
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
    stock: Stock, tool: Tool, request: FacingRequest, params: CuttingParams
) -> list[str]:
    """Programme G-code complet du surfaçage."""
    with _tracer.start_as_current_span("cam.facing") as span:
        moves = facing_moves(stock, tool, request, params)
        span.set_attribute("dinosoft.moves", len(moves))
        return to_grbl_gcode(
            moves,
            spindle_rpm=params.spindle_rpm,
            feed_mm_per_min=params.feed_mm_per_min,
            plunge_mm_per_min=params.plunge_mm_per_min,
            safe_z=request.safe_z_mm,
            program_name="facing",
        )
