"""Post-processeur G-code pour la famille grbl (grbl, grblHAL, FluidNC)."""

from collections.abc import Sequence
from typing import Literal

from pydantic import BaseModel, ConfigDict


class Move(BaseModel):
    """Un déplacement : rapide (G0) ou travail (G1)."""

    model_config = ConfigDict(frozen=True)

    kind: Literal["rapid", "feed", "plunge"]
    x: float | None = None
    y: float | None = None
    z: float | None = None


def _coords(move: Move) -> str:
    words = [
        f"{axis}{value:.3f}"
        for axis, value in (("X", move.x), ("Y", move.y), ("Z", move.z))
        if value is not None
    ]
    return " ".join(words)


def to_grbl_gcode(
    moves: Sequence[Move],
    *,
    spindle_rpm: float,
    feed_mm_per_min: float,
    plunge_mm_per_min: float,
    safe_z: float,
    spindle_warmup_s: float,
    program_name: str,
) -> list[str]:
    """Produit un programme complet, sans commentaire localisé."""
    lines = [
        f"(dinosoft {program_name})",
        "G21 G90 G17 G94",
        f"G0 Z{safe_z:.3f}",
        f"M3 S{spindle_rpm:.0f}",
        f"G4 P{spindle_warmup_s:g}",
    ]
    for move in moves:
        if move.kind == "rapid":
            lines.append(f"G0 {_coords(move)}")
        elif move.kind == "plunge":
            lines.append(f"G1 {_coords(move)} F{plunge_mm_per_min:.0f}")
        else:
            lines.append(f"G1 {_coords(move)} F{feed_mm_per_min:.0f}")
    lines += [f"G0 Z{safe_z:.3f}", "M5", "M30"]
    return lines
