"""Modèles Pydantic de la recette. Aucun texte localisé : uniquement des identifiants.

Unités : millimètres, mm/min, tr/min.
"""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, PositiveFloat, PositiveInt

Ratio = Annotated[float, Field(ge=0.0, le=1.0)]


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Stock(_Model):
    """Le brut posé sur la machine (étape 1)."""

    kind: Literal["block"] = "block"
    x: PositiveFloat
    y: PositiveFloat
    z: PositiveFloat
    material_id: str


class Tool(_Model):
    """Une fraise de la bibliothèque d'outils."""

    id: str
    kind: Literal["flat", "ball", "vbit"]
    diameter: PositiveFloat
    flutes: PositiveInt
    flute_length: PositiveFloat
    stickout: PositiveFloat


class WorkZero(_Model):
    """Où se trouve le point zéro de travail par rapport au brut."""

    x: Literal["left", "center", "right"] = "left"
    y: Literal["front", "center", "back"] = "front"
    z: Literal["top", "bottom"] = "top"


class PartSource(_Model):
    """La pièce à réaliser : fichier importé ou gabarit dessiné dans Dinosoft."""

    format: Literal["step", "stl", "obj", "3mf", "svg", "dxf", "template"]
    path: str | None = None
    template: dict[str, object] | None = None


class PreparationStep(_Model):
    """Étape 2 : rendre le brut usinable."""

    facing: bool = True
    facing_depth: Annotated[float, Field(ge=0.0, le=10.0)] = 0.5
    fixture: Literal["clamps", "screws", "tape", "vise"] = "clamps"


class RoughingStep(_Model):
    """Étape 3 : ébauche."""

    tool_id: str
    quality: Ratio = 0.5
    stock_to_leave: Annotated[float, Field(ge=0.0, le=3.0)] = 0.4


class FinishingStep(_Model):
    """Étape 4 : finition."""

    tool_id: str
    quality: Ratio = 0.7


class Recipe(_Model):
    """Recette complète, sérialisée en JSON lisible et partageable."""

    schema_version: Literal[1] = 1
    name: str
    machine_profile_id: str
    stock: Stock
    work_zero: WorkZero = WorkZero()
    part: PartSource | None = None
    tools: list[Tool] = Field(default_factory=list)
    preparation: PreparationStep = PreparationStep()
    roughing: RoughingStep | None = None
    finishing: FinishingStep | None = None
