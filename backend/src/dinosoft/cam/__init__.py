"""Calculs d'usinage : vitesses et avances, trajectoires, G-code."""

from dinosoft.cam.defaults import MachiningDefaults, load_machining_defaults
from dinosoft.cam.facing import FacingRequest, facing_program
from dinosoft.cam.feeds import CuttingParams, compute_cutting_params

__all__ = [
    "CuttingParams",
    "FacingRequest",
    "MachiningDefaults",
    "compute_cutting_params",
    "facing_program",
    "load_machining_defaults",
]
