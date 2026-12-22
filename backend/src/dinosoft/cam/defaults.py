"""Paramètres d'usinage par défaut, chargés depuis une configuration unique."""

from functools import cache
from importlib import resources
from typing import Annotated

import yaml
from pydantic import BaseModel, ConfigDict, Field, PositiveFloat, PositiveInt

Ratio = Annotated[float, Field(gt=0.0, le=1.0)]


class _Defaults(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", allow_inf_nan=False)


class SpindleDefaults(_Defaults):
    """Plage de vitesse supposée quand le profil de machine n'en donne pas."""

    min_rpm: PositiveFloat
    max_rpm: PositiveFloat
    warmup_s: Annotated[float, Field(ge=0.0)]


class FeedDefaults(_Defaults):
    """Rapports entre les avances."""

    plunge_ratio: Ratio


class FacingDefaults(_Defaults):
    """Réglages par défaut du surfaçage."""

    stepover_ratio: Ratio
    overhang_ratio: Annotated[float, Field(ge=0.0, le=1.0)]
    safe_z_mm: PositiveFloat


class StockLimits(_Defaults):
    """Bornes acceptées pour les dimensions du brut."""

    min_dimension_mm: PositiveFloat


class PartImportDefaults(_Defaults):
    """Réglages de l'import des dessins de pièce."""

    curve_tolerance_mm: PositiveFloat
    min_margin_mm: Annotated[float, Field(ge=0.0)]
    max_file_mb: PositiveFloat
    upload_overhead_kb: Annotated[float, Field(ge=0.0)]
    """Marge ajoutée à ``max_file_mb`` pour l'enveloppe de l'envoi (formulaire multipart)."""
    max_points: PositiveInt
    max_file_name_chars: PositiveInt
    """Longueur maximale du nom du fichier envoyé, en caractères Unicode."""


class MachiningDefaults(_Defaults):
    """Ensemble des paramètres d'usinage par défaut."""

    spindle: SpindleDefaults
    feeds: FeedDefaults
    stock_limits: StockLimits
    part_import: PartImportDefaults
    facing: FacingDefaults


@cache
def load_machining_defaults() -> MachiningDefaults:
    """Charge les paramètres livrés avec Dinosoft."""
    text = resources.files("dinosoft.cam").joinpath("data/machining.yaml").read_text("utf-8")
    return MachiningDefaults.model_validate(yaml.safe_load(text))
