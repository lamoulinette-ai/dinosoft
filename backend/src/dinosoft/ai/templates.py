"""Gabarits de pièces paramétriques que le modèle de langage remplit.

Chaque gabarit borne ses cotes : une réponse hors limites est rejetée et redemandée.
"""

from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

Millimetres = Annotated[float, Field(gt=0.0, le=2000.0)]


class _Template(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Hole(_Template):
    """Perçage traversant, positionné depuis le coin avant gauche."""

    x: Annotated[float, Field(ge=0.0)]
    y: Annotated[float, Field(ge=0.0)]
    diameter: Annotated[float, Field(gt=0.0, le=200.0)]


class PlateTemplate(_Template):
    """Plaque rectangulaire, avec perçages, rayon d'angle et chanfrein facultatifs."""

    kind: Literal["plate"] = "plate"
    length: Millimetres
    width: Millimetres
    thickness: Annotated[float, Field(gt=0.0, le=200.0)]
    corner_radius: Annotated[float, Field(ge=0.0)] = 0.0
    chamfer: Annotated[float, Field(ge=0.0)] = 0.0
    holes: list[Hole] = Field(default_factory=list)

    @model_validator(mode="after")
    def _check_geometry(self) -> Self:
        if self.corner_radius * 2 > min(self.length, self.width):
            raise ValueError("corner_radius too large for the plate")
        if self.chamfer >= self.thickness:
            raise ValueError("chamfer must be smaller than thickness")
        for hole in self.holes:
            r = hole.diameter / 2
            if not (r <= hole.x <= self.length - r and r <= hole.y <= self.width - r):
                raise ValueError(f"hole at ({hole.x}, {hole.y}) is outside the plate")
        return self


class SpacerTemplate(_Template):
    """Entretoise cylindrique percée."""

    kind: Literal["spacer"] = "spacer"
    outer_diameter: Millimetres
    inner_diameter: Annotated[float, Field(ge=0.0)]
    height: Annotated[float, Field(gt=0.0, le=200.0)]

    @model_validator(mode="after")
    def _check_bore(self) -> Self:
        if self.inner_diameter >= self.outer_diameter:
            raise ValueError("inner_diameter must be smaller than outer_diameter")
        return self


PartTemplate = Annotated[PlateTemplate | SpacerTemplate, Field(discriminator="kind")]
