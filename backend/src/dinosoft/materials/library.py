"""Chargement et consultation des matériaux.

Les noms affichés sont traduits par l'interface (clé ``materials.<id>``).
"""

import itertools
from importlib import resources
from typing import Annotated, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, PositiveFloat

from dinosoft.errors import DinosoftError, ErrorCode


class ChipLoad(BaseModel):
    """Avance par dent recommandée pour un diamètre d'outil donné."""

    model_config = ConfigDict(frozen=True, extra="forbid", allow_inf_nan=False)

    diameter_mm: PositiveFloat
    chip_load_mm: PositiveFloat


class Material(BaseModel):
    """Un matériau usinable."""

    model_config = ConfigDict(frozen=True, extra="forbid", allow_inf_nan=False)

    id: str
    family: Literal["wood", "panel", "plastic", "metal"]
    cutting_speed_m_per_min: PositiveFloat
    depth_factor: Annotated[float, Field(gt=0.0, le=2.0)]
    """Profondeur de passe = facteur × diamètre × rigidité de la machine."""
    chip_loads: list[ChipLoad] = Field(min_length=1)

    def chip_load_for(self, diameter_mm: float) -> float:
        """Avance par dent interpolée linéairement selon le diamètre."""
        table = sorted(self.chip_loads, key=lambda c: c.diameter_mm)
        if diameter_mm <= table[0].diameter_mm:
            return table[0].chip_load_mm
        for low, high in itertools.pairwise(table):
            if diameter_mm <= high.diameter_mm:
                span = high.diameter_mm - low.diameter_mm
                ratio = (diameter_mm - low.diameter_mm) / span
                return low.chip_load_mm + ratio * (high.chip_load_mm - low.chip_load_mm)
        return table[-1].chip_load_mm


class MaterialLibrary(BaseModel):
    """Ensemble de matériaux indexés par identifiant."""

    materials: list[Material]

    def get(self, material_id: str) -> Material:
        """Retourne un matériau ou lève ``material.unknown``."""
        for material in self.materials:
            if material.id == material_id:
                return material
        raise DinosoftError(ErrorCode.MATERIAL_UNKNOWN, material_id=material_id)


def load_builtin_library() -> MaterialLibrary:
    """Charge les matériaux livrés avec Dinosoft."""
    text = resources.files("dinosoft.materials").joinpath("data/materials.yaml").read_text("utf-8")
    return MaterialLibrary.model_validate(yaml.safe_load(text))
