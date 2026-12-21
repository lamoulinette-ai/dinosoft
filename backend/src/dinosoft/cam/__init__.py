"""Calculs d'usinage : vitesses et avances, trajectoires, G-code."""

from dinosoft.cam.facing import FacingRequest, facing_program
from dinosoft.cam.feeds import CuttingParams, compute_cutting_params

__all__ = ["CuttingParams", "FacingRequest", "compute_cutting_params", "facing_program"]
