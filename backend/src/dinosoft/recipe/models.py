"""Modèles Pydantic de la recette. Aucun texte localisé : uniquement des identifiants.

Unités : millimètres, mm/min, tr/min.
"""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    PositiveFloat,
    PositiveInt,
    StringConstraints,
)

from dinosoft.text import strip_invisible

Ratio = Annotated[float, Field(ge=0.0, le=1.0)]


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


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


class Point(_Model):
    """Point du plan, en millimètres."""

    x: float
    y: float


class Polyline(_Model):
    """Suite de points ; fermée si le dernier point rejoint le premier."""

    points: list[Point] = Field(min_length=2)
    closed: bool


class BoundingBox(_Model):
    """Boîte englobante alignée sur les axes, en millimètres."""

    min_x: float
    min_y: float
    max_x: float
    max_y: float


type SourceUnit = Literal[
    "mm",
    "cm",
    "in",
    "px",
    "ft",
    "mi",
    "m",
    "km",
    "uin",
    "mil",
    "yd",
    "angstrom",
    "nm",
    "um",
    "dm",
    "dam",
    "hm",
    "gm",
    "au",
    "ly",
    "pc",
    "us_ft",
    "us_in",
    "us_yd",
    "us_mi",
]
"""Unité du fichier d'origine : SVG (``px`` sans unité) ou ``$INSUNITS`` du DXF."""


class PartGeometry(_Model):
    """Contours 2D d'une pièce importée, en millimètres."""

    polylines: list[Polyline] = Field(min_length=1)
    bounding_box: BoundingBox
    source_unit: SourceUnit


class PartPlacement(_Model):
    """Position du coin avant gauche de la pièce par rapport à celui du brut."""

    offset_x_mm: float
    offset_y_mm: float
    rotation_deg: Literal[0, 90, 180, 270] = 0
    margin_mm: float | None = Field(default=None, ge=0.0)


type PartFileFormat = Literal["svg", "dxf"]


class PartSource(_Model):
    """La pièce à réaliser : fichier importé ou gabarit dessiné dans Dinosoft."""

    format: Literal["step", "stl", "obj", "3mf", "svg", "dxf", "template"]
    path: str | None = None
    file_name: str | None = None
    template: dict[str, object] | None = None
    placement: PartPlacement | None = None


class PartView(_Model):
    """Pièce importée telle que l'interface l'affiche."""

    file_name: str
    format: PartFileFormat
    geometry: PartGeometry
    """Géométrie ramenée à l'origine, sans rotation."""
    placement: PartPlacement | None
    """Placement choisi ; ``None`` : pièce centrée automatiquement."""
    effective_placement: PartPlacement | None
    """Placement appliqué (choisi ou centré) ; ``None`` tant que la recette n'a pas de brut."""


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


def _clean_name(value: object) -> object:
    return strip_invisible(value) if isinstance(value, str) else value


type RecipeName = Annotated[
    str, StringConstraints(min_length=1, max_length=120), BeforeValidator(_clean_name)
]
"""Nom de recette sans caractères Unicode Cc et Cf ni espaces en bord, 1 à 120 caractères."""


class RecipeDraft(_Model):
    """Données nécessaires pour créer une recette brouillon."""

    name: RecipeName
    machine_profile_id: str


class RecipeRename(_Model):
    """Nouveau nom d'une recette."""

    name: RecipeName


class RecipeSummary(_Model):
    """Recette dans une liste."""

    id: str
    name: str
    updated_at: datetime
    has_stock: bool
    has_part: bool


class Recipe(_Model):
    """Recette complète, sérialisée en JSON lisible et partageable."""

    schema_version: Literal[1] = 1
    name: str
    machine_profile_id: str
    stock: Stock | None = None
    """Absent tant que l'étape Brut n'a pas été remplie."""
    work_zero: WorkZero = WorkZero()
    part: PartSource | None = None
    tools: list[Tool] = Field(default_factory=list)
    preparation: PreparationStep = PreparationStep()
    roughing: RoughingStep | None = None
    finishing: FinishingStep | None = None
