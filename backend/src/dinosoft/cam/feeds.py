"""Vitesses et avances : matière × outil × rigidité de la machine."""

import math

from pydantic import BaseModel, ConfigDict

from dinosoft.cam.defaults import MachiningDefaults
from dinosoft.machine.profile import MachineProfile
from dinosoft.materials.library import Material
from dinosoft.recipe.models import Tool


class CuttingParams(BaseModel):
    """Paramètres de coupe proposés à l'utilisateur (modifiables en mode Expert)."""

    model_config = ConfigDict(frozen=True)

    spindle_rpm: float
    feed_mm_per_min: float
    plunge_mm_per_min: float
    depth_per_pass_mm: float
    manual_spindle: bool
    """Vrai si la vitesse de broche doit être réglée à la main (défonceuse)."""


def compute_cutting_params(
    material: Material, tool: Tool, profile: MachineProfile, defaults: MachiningDefaults
) -> CuttingParams:
    """Calcule des paramètres de coupe bornés par les limites de la machine."""
    spindle = profile.spindle
    max_rpm = spindle.max_rpm or defaults.spindle.max_rpm
    min_rpm = spindle.min_rpm or defaults.spindle.min_rpm
    ideal_rpm = material.cutting_speed_m_per_min * 1000.0 / (math.pi * tool.diameter)
    rpm = min(max(ideal_rpm, min_rpm), max_rpm)

    feed = rpm * tool.flutes * material.chip_load_for(tool.diameter) * profile.rigidity
    max_xy = min(profile.max_rate_mm_per_min.x, profile.max_rate_mm_per_min.y)
    feed = min(feed, max_xy)
    plunge = min(feed * defaults.feeds.plunge_ratio, profile.max_rate_mm_per_min.z)

    depth = material.depth_factor * tool.diameter * profile.rigidity
    depth = min(depth, tool.flute_length)

    return CuttingParams(
        spindle_rpm=round(rpm, -2),
        feed_mm_per_min=round(feed),
        plunge_mm_per_min=round(plunge),
        depth_per_pass_mm=round(depth, 2),
        manual_spindle=spindle.kind in {"manual", "relay"},
    )
